from app.database.connection import engine
from app.database.base import Base

# Import models so SQLAlchemy registers them
from app.models import Document, DocumentChunk, Conversation, ChatMessage

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")