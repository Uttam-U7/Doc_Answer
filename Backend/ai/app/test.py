
from app.database.connection import SessionLocal

from app.services.embedding_service import (
    generate_query_embedding
)

from app.services.retrieval_service import (
    retrieve_relevant_chunks
)

from app.services.answer_service import generate_answer


question = "What are the check-in and check-out timings?"

query_embedding = generate_query_embedding(question)

db = SessionLocal()

try:
    retrieved_chunks = retrieve_relevant_chunks(
        db=db,
        query_embedding=query_embedding,
        limit=5
    )

    print("\nRetrieved chunks:", len(retrieved_chunks))

    answer = generate_answer(
        question=question,
        retrieved_chunks=retrieved_chunks
    )

    print("\nChatbot answer:")
    print(answer)

finally:
    db.close()
