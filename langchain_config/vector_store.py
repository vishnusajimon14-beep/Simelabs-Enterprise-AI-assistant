from pinecone import Pinecone
from langchain_pinecone import PineconeVectorStore
from langchain_config.config import PINECONE_INDEX_NAME,PINECONE_API_KEY
from langchain_config.embedding import get_embedding

def get_vectorstore():
    pc=Pinecone(api_key=PINECONE_API_KEY)
    index=pc.Index(PINECONE_INDEX_NAME)
    
    vectorstore=PineconeVectorStore(
        index=index,
        embedding=get_embedding()
    )
    return vectorstore
