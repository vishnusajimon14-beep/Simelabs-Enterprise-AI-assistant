import os
from dotenv import load_dotenv
load_dotenv()

PINECONE_API_KEY=os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME=os.getenv("PINECONE_INDEX_NAME")
OPENROUTER_API_KEY=os.getenv("OPENROUTER_API_KEY")
