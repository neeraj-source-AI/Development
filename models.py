from pydantic import BaseModel, EmailStr


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    response: str
    booking_updated: bool = False
