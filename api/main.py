# import response
from logger_config import setup_logger
setup_logger()
from models.chatrequest import ChatReqest
from models.useronly import useronly
from models.conversationRequest import conversationRequest
from services.chatbot_Services import get_answer,stream_answer
from services.redis_trail import get_all_message,create_conversation,get_conversation
from services.session_services import create_conversation_id
from fastapi import FastAPI,HTTPException
from fastapi.responses import StreamingResponse
import logging
logger=logging.getLogger(__name__)
api=FastAPI()
# @api.post("/chat",
#           response_model=chatresponse,
#           status_code=200)
# def chat(request:ChatReqest):
#     try:
#         logger.info("trying to get answer question and user passed")
#         answer,sources=get_answer(request.question,request.user_id)
#         logger.info("got the response ,spi is working")
#         return chatresponse(answer=answer,sources=sources)
#     except Exception:
#         logger.exception("failed tp get reponse for get answer using api")
#         raise HTTPException(
#             status_code=500,
#             detail=f"someproblem occur to generate response"
#         )
@api.get("/history/{user_id}/{conversation_id}")
def history(user_id: str,conversation_id: str):
    try:
        logger.info("trying to get the history of the chat using user_id")
        messages=get_all_message(user_id,conversation_id)
        logger.info("whole data lodded ")
        return messages
    except Exception:
        logger.exception("unable to fetch historical data from redis/problem ocured at api end")
        raise HTTPException(status_code=500,detail="unable to fetch historical message from get all messages")

@api.get("/get_conversation/{user_id}")
def get_conversation_api(user_id: str):
    try:
        logger.info("trying to get the list of conversation from the redis")
        conversation=get_conversation(user_id)
        logger.info("got the info about the conversation")
        return conversation
    except Exception as e:
        logger.exception("failed at get conversaton set")
        raise HTTPException(status_code=500,details="failed at get conversation block")

@api.post("/chat-stream")
def chat_stream(request:ChatReqest):
    try:
        logger.info("entry into the streamblock")
        return StreamingResponse(
            stream_answer(request.question,request.user_id,request.conversation_id),media_type="text/event-stream"
        )
    except Exception:
        logger.exception("streaming failed")
        raise HTTPException(status_code=500,detail="failed to stream responses")

@api.post("/create_conversation")
def create_conversation_api(request:conversationRequest):
    try:
        logger.info("enrty into crete conversation section")
        create_conversation(request.user_id,request.conversation_id)
    except Exception as e:
        logger.exception("something broke at the create conversation api block in fast api")
        raise

@api.post("/new_chat")
def create_new_chat_api(request:useronly):
    try:
        conversation_id=create_conversation_id()
        create_conversation(request.user_id,conversation_id)
        return {"conversation_id" :conversation_id}
    except Exception as e:
        logger.exception("error occured at the create _newchat api block")
        raise HTTPException(status_code=500,detail="failed at new chat api section")

