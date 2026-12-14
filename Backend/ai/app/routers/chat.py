from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
import time
import uuid
import logging
from app.services.conversation_service import (
    build_contextual_query, 
    handle_conversational_message
    )
import re
from app.database.connection import get_db

from app.models.conversation import Conversation
from app.models.chat_message import ChatMessage

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ChatSource
)

from app.services.embedding_service import generate_query_embedding
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.answer_service import generate_answer
from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
from app.core.limiter import limiter


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["Chat"]
)


@router.post("/ask", response_model=ChatResponse)
@limiter.limit("10/minute")
def ask_question(
    request: Request,
    chat_request: ChatRequest,
    db: Session = Depends(get_db)
):
    try:
        total_start = time.perf_counter()

        # 1. Create or retrieve conversation

        if chat_request.conversation_id:

            if not re.fullmatch(r"[a-fA-F0-9]{32}", chat_request.conversation_id):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid conversation ID"
               )


            conversation = db.get(
                Conversation,
                chat_request.conversation_id
            )

            if not conversation:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found"
                )

        else:
            conversation = Conversation(
                id=uuid.uuid4().hex
            )

            db.add(conversation)
            db.flush()

        conversation_id = conversation.id

        # 2. Retrieve previous conversation messages

        previous_messages = db.execute(
            select(ChatMessage)
            .where(
                ChatMessage.conversation_id == conversation_id
            )
            .order_by(ChatMessage.created_at.desc())
            .limit(6)
        ).scalars().all()

        previous_messages.reverse()

        # 3. Save current user message

        user_message = ChatMessage(
            conversation_id=conversation_id,
            role="user",
            content=chat_request.question
        )

        db.add(user_message)

        # Commit before external Gemini API calls
        db.commit()

        # Handle greetings and simple conversational messages

        conversational_answer = handle_conversational_message(
            chat_request.question
        )

        if conversational_answer:

            assistant_message = ChatMessage(
                conversation_id=conversation_id,
                role="assistant",
                content=conversational_answer
            )

            db.add(assistant_message)
            db.commit()

            return ChatResponse(
                conversation_id=conversation_id,
                answer=conversational_answer,
                sources=[]
            )

        RELEVANCE_THRESHOLD = 0.40

        # 4. Generate query embedding

        stage_start = time.perf_counter()

        contextual_query = build_contextual_query(
            question=chat_request.question,
            previous_messages=previous_messages
        )

        query_embedding = generate_query_embedding(
            contextual_query
        )

        embedding_time = time.perf_counter() - stage_start

        # 5. Retrieve relevant document chunks

        stage_start = time.perf_counter()

        retrieved_results = retrieve_relevant_chunks(
            db=db,
            query_embedding=list(query_embedding),
            limit=5
        )

        retrieval_time = time.perf_counter() - stage_start

        relevant_results = [
            (result[0], float(result[1]))
            for result in retrieved_results
            if float(result[1]) <= RELEVANCE_THRESHOLD
        ]

        retrieved_chunks = [
            result[0] for result in relevant_results
        ]

        # 6. Generate answer

        stage_start = time.perf_counter()

        answer = generate_answer(
            question=chat_request.question,
            retrieved_chunks=retrieved_chunks
        )

        generation_time = time.perf_counter() - stage_start

        # 7. Save assistant response

        assistant_message = ChatMessage(
            conversation_id=conversation_id,
            role="assistant",
            content=answer
        )

        db.add(assistant_message)
        db.commit()

        # 8. Prepare source references

        sources = []
        seen_sources = set()

        for chunk, distance in relevant_results:

            source_key = (
                chunk.document_id,
                chunk.page_number
            )

            if source_key in seen_sources:
                continue

            seen_sources.add(source_key)

            sources.append(
                ChatSource(
                    document_id=chunk.document_id,
                    filename=chunk.document.filename,
                    page_number=chunk.page_number,
                    distance=float(distance)
                )
            )

        # 9. Performance logging

        total_time = time.perf_counter() - total_start

        logger.info(
            "CHAT PERFORMANCE | Embedding: %.2fs | "
            "Retrieval: %.2fs | Generation: %.2fs | Total: %.2fs",
            embedding_time,
            retrieval_time,
            generation_time,
            total_time
        )
        print(
            f"CHAT PERFORMANCE | "
            f"Embedding: {embedding_time:.2f}s | "
            f"Retrieval: {retrieval_time:.2f}s | "
            f"Generation: {generation_time:.2f}s | "
            f"Total: {total_time:.2f}s",
            flush=True
        )

        # 10. Return response

        return ChatResponse(
            conversation_id=conversation_id,
            answer=answer,
            sources=sources
        )
    except HTTPException:
        db.rollback()
        raise

    except Exception as error:
        db.rollback()
        logger.exception("Chat API failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process your question"
        ) from error