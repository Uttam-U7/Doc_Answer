from sqlalchemy import text

from app.database.connection import engine
from app.database.base import Base

# Import models so SQLAlchemy registers them
from app.models import Document, DocumentChunk, Conversation, ChatMessage

with engine.begin() as connection:
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

Base.metadata.create_all(bind=engine)

with engine.begin() as connection:
    connection.execute(
        text("ALTER TABLE documents ADD COLUMN IF NOT EXISTS file_content BYTEA")
    )

print("Database tables created successfully!")