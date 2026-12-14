from pydantic import BaseModel, Field, field_validator
class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty")

        return value


class ChatSource(BaseModel):
    document_id: str
    filename: str
    page_number: int
    distance: float


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    sources: list[ChatSource]