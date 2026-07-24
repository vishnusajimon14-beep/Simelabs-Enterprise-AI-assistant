from redis import Redis
import json
import os
from langchain_core.messages import HumanMessage,AIMessage
from datetime import datetime
r=Redis(host="localhost",port=6379,decode_responses=True)
# r=Redis(host=os.getenv("REDIS_HOST","localhost"),port=6379,decode_responses=True)
import logging
logger=logging.getLogger(__name__)
def save_user(user_id):
    r.set(f"user:{user_id}","Active")
def save_message(user_id,conversation_id,role,content):
    try:
        r.rpush(f"chat:{user_id}:{conversation_id}",
                json.dumps(
                    {
                        "role":role,
                        "content":content
                    }
                ))
        logger.info("chat message saved succesfuly")
    except Exception:
        logger.exception("failed to save messages/problem at redis page")
        raise

def get_chat_history(user_id,conversation_id):
    try:
        messages=r.lrange(
            f"chat:{user_id}:{conversation_id}",
            -20,-1
        )
        logger.info("loaded last 10 chat messages")
        history=[]
        for msg in messages:
            msg=json.loads(msg)
            if msg["role"]=="user":
                history.append(HumanMessage(content=msg["content"]))
            else:
                history.append(AIMessage(content=msg["content"]))
        logger.info("sucessfuly got the history")
        return history
    except Exception:
        logger.exception("failed to get chat history for context awareness,problem at redis page")
        raise

def get_all_message(user_id,conversation_id):
    try:
        logger.info("load whole chat for streamlit")
        messages=r.lrange(f"chat:{user_id}:{conversation_id}",0,-1)
        logger.info("succesfull")
        return [
            json.loads(msg)
            for msg in messages]
    except Exception:
        logger.exception("fail to get whole chathistory for the  UI problem at redis page")
        raise
def create_conversation(user_id,conversation_id):
    conversation={
        "conversation_id":conversation_id,
        "title":"New chat",
        "Created at": datetime.now().isoformat()    }
    r.rpush(f"user_conversation:{user_id}",json.dumps(conversation))

def get_conversation(user_id):
    try:
        logger.info("add side bar conversation so we can know user conversation")
        conversations=r.lrange(f"user_conversation:{user_id}",0,-1)
        return [
            json.loads(conversation)
            for conversation in conversations
        ]
    except Exception as e:
        logger.exception("error occured at get_Conversation function")

def update_chat_title(user_id,conversation_id,question):
    try:
        logger.info("updating the chat title")
        conversations=r.lrange(f"user_conversation:{user_id}",0,-1)
        for i,conv in enumerate(conversations):
            conv=json.loads(conv)
            if conv["conversation_id"]==conversation_id:
                if conv["title"]=="New chat":
                    title=question.strip()
                    if len(title) >20:
                        title=title[:20]+"..."
                    conv["title"]=title
                    r.lset(f"user_conversation:{user_id}",i,json.dumps(conv))
                    logger.info("title changed based on new question")
                break
        logger.info("new chat changed so no title change already changed")
    except Exception as e:
        logger.exception("some error occure at update chat title block check it out")
        raise

        



