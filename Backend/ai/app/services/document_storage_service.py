from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk


def save_document_chunks(
    db: Session,
    document_id: str,
    chunks: list[dict],
    embeddings: list[list[float]]
):

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count mismatch")

    chunk_records = []

    for chunk, embedding in zip(chunks, embeddings):

        record = DocumentChunk(
            document_id=document_id,
            page_number=chunk["page_number"],
            chunk_index=chunk["chunk_index"],
            content=chunk["text"],
            embedding=embedding
        )

        chunk_records.append(record)

    db.add_all(chunk_records)

    return len(chunk_records)