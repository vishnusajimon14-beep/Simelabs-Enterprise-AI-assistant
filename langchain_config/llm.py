from langchain_openai import ChatOpenAI
from langchain_config.config import OPENROUTER_API_KEY

def get_llm():
    llm=ChatOpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        model="deepseek/deepseek-chat-v3",
        streaming=True
    )
    return llm