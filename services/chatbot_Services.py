import streamlit as st
import json
from langchain_config.retriever import get_conversational_rag_chain
from services.redis_trail import get_chat_history,save_message,update_chat_title
import logging
logger=logging.getLogger(__name__)

@st.cache_resource
def get_rag_chain():
    return get_conversational_rag_chain()

def get_answer(question,user_id):
    logger.info("question recieved")
    try:
        rag_chain=get_rag_chain()
        logger.info("rag chain suceesfull")
        history=get_chat_history(user_id)
        logger.info("history loaded succesfully")
        response=rag_chain.invoke({
            "input":question,
            "chat_history":history
        })
        logger.info("response recieved")
        answer=response["answer"]
        sources=list(set(doc.metadata.get("source")
                        for doc in response["context"]))
        save_message(user_id,"user",question)
        save_message(user_id,"assistant",answer)
        logger.info("message saved in redis")
        return answer,sources
    except Exception:
        logger.exception("error occured in get anwer block check here")
        raise
def stream_answer(question,user_id,conversation_id):
    logger.info("question recieved in the streaming block code of chatservices")
    try:
        print("="*25)
        rag_chain=get_rag_chain()
        history=get_chat_history(user_id,conversation_id)
        logger.info("we got the rag chain and the history from the uesrid")
        print("-"*25)
        update_chat_title(user_id,conversation_id,question)
        full_answer=""  
        sources=[]
        for chunk in rag_chain.stream({
            "input": question,
            "chat_history": history}):
            # print(type(chunck))
            print("chunck kitty",chunk)
            # yield chunck
            if "context" in chunk:
                sources=list(set(
                    doc.metadata.get("source")
                    for doc in chunk["context"]
                    if doc.metadata.get("source")
                ))
            
            if "answer" in chunk:
                token=chunk["answer"]
                if token:
                    print("yeild token",token)
                    full_answer+=token
                    yield (f"event: token\n"
                           f"data: {json.dumps({'text': token})}\n\n")
        save_message(user_id,conversation_id,"user",question)
        save_message(user_id,conversation_id,"assistant",full_answer)
        yield (f"event: sources\n"
              f"data: {json.dumps({'sources': sources})}\n\n")
        yield (
        "event: done\n"
        "data: {}\n\n"
                )
        logger.info("chatsaved successfully")
        

    except Exception:
        logger.info("error occured inside the stream answer block ")
        raise

# def create_new_chat(cookies,user_id):
#     conversation_id=create_conversation_id()
#     create_conversation(user_id,conversation_id)
#     cookies["conversation_id"]=conversation_id
#     cookies.save()
#     return conversation_id