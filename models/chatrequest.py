from pydantic import BaseModel
class ChatReqest(BaseModel):
    user_id:str
    question:str
    conversation_id:str
