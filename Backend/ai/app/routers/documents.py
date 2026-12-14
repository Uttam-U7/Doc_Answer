from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi import APIRouter, UploadFile, File, HTTPException
import re

from app.services.pdf_service import extract_pdf_pages
from app.services.chunking_service import chunk_pages
from app.services.embedding_service import generate_embeddings
from app.services.document_storage_service import save_document_chunks
from fastapi import Depends
from sqlalchemy.orm import Session
from app.core.admin_auth import require_admin
from app.database.connection import get_db
from app.models.document import Document
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
    dependencies=[Depends(require_admin)]
)

MAX_FILE_SIZE = 4 * 1024 * 1024


def _extract_pdf_content(file_content: bytes):
    with TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "document.pdf"
        file_path.write_bytes(file_content)
        return extract_pdf_pages(str(file_path))

@router.get("/")
def get_all_documents(db: Session = Depends(get_db)):

    documents = (
        db.query(Document)
        .order_by(Document.created_at.desc())
        .all()
    )

    return [
        {
            "document_id": document.id,
            "filename": document.filename,
            "file_size": document.file_size,
            "status": document.status,
            "created_at": document.created_at
        }
        for document in documents
    ]

@router.post("/upload")
async def upload_document(
    file : UploadFile = File(...),
    db:Session = Depends(get_db)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename provided"
        )
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )
    file_id = uuid4().hex
    stored_path =f"{file_id}.pdf"

    total_size = 0
    first_chunk = True
    file_content = bytearray()

    try :
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break

            if first_chunk:
                if not chunk.startswith(b"%PDF-"):
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid PDF file"
                    )

                first_chunk = False
            total_size += len(chunk)

            if total_size > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail="File size exceeds the maximum limit of 4 MB"
                )
            file_content.extend(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Empty file uploaded"
            )

        document = Document(
                    id=file_id,
                    filename=file.filename,
                    stored_filename=stored_path,
                    file_path=stored_path,
                    file_content=bytes(file_content),
                    file_size=total_size,
                    status="UPLOADED"
                )

        db.add(document)

        db.commit()
        return {
            "message": "PDF uploaded successfully",
            "document_id": file_id,
            "original_filename": file.filename,
            "stored_filename": stored_path,
            "file_size": total_size,
            "status": "UPLOADED"
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as error:
        db.rollback()
        logger.exception("Document upload failed")
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the file"
        ) from error

    finally:
        await file.close()

@router.post("/{document_id}/process")
def process_document(
    document_id: str,
    db: Session = Depends(get_db)
):

    # 1. Validate document ID
    if not re.fullmatch(r"[a-fA-F0-9]{32}", document_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID"
        )

    # 2. Find document in PostgreSQL
    document = db.get(Document, document_id)

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_content = document.file_content
    if not file_content:
        raise HTTPException(
            status_code=404,
            detail="PDF content not found"
        )
    db.rollback()

    try:
        # 4. Extract PDF text
        pages = _extract_pdf_content(file_content)

        # 5. Generate chunks
        chunks = chunk_pages(pages)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No extractable text found in PDF"
            )

        # 6. Generate Gemini embeddings
        texts = [chunk["text"] for chunk in chunks]

        embeddings = generate_embeddings(texts)

        document = db.get(Document, document_id)

        if not document:
            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        # 7. Save chunks and embeddings in PostgreSQL
        total_chunks = save_document_chunks(
            db=db,
            document_id=document_id,
            chunks=chunks,
            embeddings=embeddings
        )

        # 8. Update document status
        document.status = "READY"
        db.commit()

        return {
            "message": "Document processed successfully",
            "document_id": document_id,
            "total_pages": len(pages),
            "total_chunks": total_chunks,
            "status": document.status
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as error:
        db.rollback()

        logger.exception("Document processing failed")

        raise HTTPException(
            status_code=500,
            detail="Document processing failed"
        ) from error


@router.get("/{document_id}/extract")
def extract_document(
    document_id: str,
    db: Session = Depends(get_db)
):

    # 1. Validate document ID format
    if not re.fullmatch(r"[a-fA-F0-9]{32}", document_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID"
        )

    document = db.get(Document, document_id)
    if not document or not document.file_content:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # 3. Extract PDF content
    try:
        pages = _extract_pdf_content(document.file_content)

        return {
            "document_id": document_id,
            "total_pages": len(pages),
            "pages_with_text": sum(
                1 for page in pages if page["text"]
            ),
            "pages": pages
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db)
):

    if not re.fullmatch(r"[a-fA-F0-9]{32}", document_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID"
        )

    document = db.get(Document, document_id)

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        db.delete(document)
        db.commit()

        return {
            "message": "Document deleted successfully",
            "document_id": document_id
        }

    except Exception as error:
        db.rollback()

        logger.exception("Document deletion failed")

        raise HTTPException(
            status_code=500,
            detail="Document deletion failed"
        ) from error

        
