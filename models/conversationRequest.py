from pydantic import BaseModel
class conversationRequest(BaseModel):
    user_id:str
    conversation_id:str
