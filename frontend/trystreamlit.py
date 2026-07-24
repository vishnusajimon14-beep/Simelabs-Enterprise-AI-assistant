from logger_config import setup_logger
setup_logger()
import logging
import streamlit as st
import time
import json
import httpx
import requests
from cookie_manager import get_or_create_user_id,create_or_get_converstaion_id
from streamlit_cookies_manager import EncryptedCookieManager
# from services.redis_trail import create_conversation,get_conversation
# from services.chatbot_Services import create_new_chat
import os 
from dotenv import load_dotenv
load_dotenv()
Base_url=os.getenv("Base_url")
Base_url_trail=os.getenv("Base_url_trail")
logger=logging.getLogger(__name__)

st.set_page_config(page_title="Simelabs chatbot ")
st.title("simelabs chatbot")
cookies=EncryptedCookieManager(
    prefix="simelabs",
    password="change-this-secret-key"
)
if not cookies.ready():
    logger.info("loading the cokkies ,wait for sometime")
    with st.spinner("loading cookies"):
       time.sleep(2)
    st.rerun()
st.write("cookies isready",cookies.ready())
user_id=get_or_create_user_id(cookies)
if user_id is None:
    logger.info("user id is none some cookie is not loaded yet")
    # print("user id is none some problem occured")
    st.stop()
conversation_id,is_new=create_or_get_converstaion_id(cookies)
if conversation_id is None:
    st.stop()
if is_new:
    # create_conversation(user_id,conversation_id)
    requests.post(f"{Base_url_trail}/create_conversation",
                  json={
                      "user_id": user_id,
                       "conversation_id": conversation_id  })
st.code(user_id)
# save_user(user_id)
# messages=get_all_message(user_id)

with st.sidebar:
    st.title("Navigation section")
    if st.button("click to create new chat"):
        # create_new_chat(cookies,user_id)
        response=requests.post(f"{Base_url_trail}/new_chat",
                      json={
                          "user_id": user_id
                      })
        conversation_id=response.json()["conversation_id"]
        cookies["conversation_id"]=conversation_id
        cookies.save()
        st.rerun()
    response=requests.get(f"{Base_url_trail}/get_conversation/{user_id}")
    conversation=response.json()
    st.markdown("---------")
    for conv in conversation:
        if st.button(
            conv["title"],key=conv["conversation_id"]
        ):
            cookies["conversation_id"]=conv["conversation_id"]
            cookies.save()
            st.rerun()


logger.info("feching history of chat using api")
response=requests.get(f"{Base_url_trail}/history/{user_id}/{conversation_id}")
messages=response.json()
for msg in messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
question=st.chat_input("ASK A QUESTION")
logger.info("question is send from streamlit ui ")


if question:
    with st.chat_message("user"):
        st.write(question)
    # answer,sources=get_answer(question,user_id)

    # try:
    #     logger.info("sending request to fast api")
    #     response=requests.post(f"{Base_url}/chat",
    #                         json={
    #                             "question":question,
    #                             "user_id":user_id
    #                         })
    #     response.raise_for_status()
    #     data=response.json()
    #     answer=data["answer"]
    #     sources=data["sources"]
    #     logger.info("response recieved sucessfuly")
    # except Exception:
    #     logger.exception("failed to get the response from the fast api")
    #     st.error("something went wrong while generating the answer,wait and try again later")
    # with st.chat_message("assistant"):
    #     st.write(answer)
    #     with st.expander("Sources"):
    #         for source in sources:
    #             st.write(source)
    answer=""
    sources=[]
    with st.chat_message("assistant"):
        response_placeholder=st.empty()
    try:
        logger.info("entering the streming block of fronend and passing to fast api")
        with httpx.stream(
            "POST",f"{Base_url_trail}/chat-stream",
            json={
                "question":question,
                "user_id":user_id,
                "conversation_id":conversation_id},timeout=None
        ) as response:
            response.raise_for_status()
            current_event=None
            for line in response.iter_lines():
                
                print("LINE:", repr(line))
                if not line:
                    continue
                if line.startswith("event:"):
                    current_event=line.replace("event:","").strip()
                elif line.startswith("data:"):
                    data=line.replace("data:","").strip()
                    payload=json.loads(data)
                    if current_event=="token":
                        answer+=payload["text"]
                        response_placeholder.markdown(answer)
                    elif current_event=="sources":
                        sources=payload["sources"]
                    elif current_event=="done":
                        break
        logger.info("streaming compelete")
        with st.expander("sources"):
            for source in sources:
                st.write(source)
    except Exception as e:
        logger.exception("error in the streamlit data passing to fast api block")
        st.error("something faied at streaming block wait a moment")
st.markdown("---")

st.markdown(
    """
    <div style='text-align:center'>
        © 2026 SimeLabs Technologies Pvt Ltd<br>
        Powered by RAG + Pinecone + DeepSeek
    </div>
    """,
    unsafe_allow_html=True
)
