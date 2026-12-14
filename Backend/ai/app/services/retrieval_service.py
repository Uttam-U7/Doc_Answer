
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk


def retrieve_relevant_chunks(
    db: Session,
    query_embedding: list[float],
    limit: int = 5
):
    if len(query_embedding) != 768:
        raise ValueError("Query embedding must have 768 dimensions")

    if limit <= 0:
        raise ValueError("Limit must be greater than zero")

    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    ).label("distance")

    statement = (
        select(DocumentChunk, distance)
        .order_by(distance)
        .limit(limit)
    )

    results = db.execute(statement).all()

    return results
