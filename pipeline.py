import pandas as pd
from langchain_core.documents import Document
import os
from dotenv import load_dotenv
from pinecone import Pinecone
from langchain_pinecone import PineconeVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

def pipeline():
    try:

        df=pd.read_csv("simelabs_knowledge_base.csv")
        documents=[]
        for _,row in df.iterrows():
            url = row["url"]

            if "/services/" in url:
                page_type = "service"

            elif "/careers/" in url:
                page_type = "career"

            elif "/industries/" in url:
                page_type = "industry"

            elif "/company/" in url:
                page_type = "company"

            else:
                page_type = "general"
            
            content = f"""
            URL: {url}

            {row['content']}
            """

            doc = Document(
                page_content=content,
                metadata={
                    "source": url,
                    "type": page_type
                }
            )

            documents.append(doc)
        print(f"documents:{len(documents)}")
        # print(documents[0])

        

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )

        chunks = splitter.split_documents(documents)
        print(f"Total Chunks: {len(chunks)}")

        
        embedding=HuggingFaceEmbeddings(
            model_name="BAAI/bge-small-en-v1.5"
        )
        # vector = embedding.embed_query("Artificial Intelligence")
        # print(len(vector))

        load_dotenv()

        PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
        PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
        OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
        pc = Pinecone(
            api_key=PINECONE_API_KEY
        )
        index = pc.Index(PINECONE_INDEX_NAME)
        stats=index.describe_index_stats()
        namespaces=list(stats["namespaces"].keys())

        if not os.path.exists("active_namespace.txt"):
            if len(namespaces)==0:
                current_namespace=None
                new_namespace="v1"
        else:
            with open("active_namespace.txt","r") as f:
                current_namespace=f.read().strip()
            if current_namespace=="v1":
                new_namespace="v2"
            elif current_namespace=="v2":
                new_namespace="v1"
            else:
                raise ValueError(f"Invalid namespace{current_namespace}")
        print(f"current namespace:{current_namespace}")
        print(f"uploading to:{new_namespace}")
        index.delete(delete_all=True,namespaces=new_namespace)
        PineconeVectorStore.from_documents(
                documents=chunks,
                embedding=embedding,
                index_name=PINECONE_INDEX_NAME,
                namespace=new_namespace
            )
        print("upload complete")
        with open("active_namespace.txt","w") as f:
            f.write(new_namespace)
        print("switched active namespace to",new_namespace)
        if current_namespace is not None:
            index.delete(delete_all=True,namespace=current_namespace)
            print(f"deleted old namespace,{current_namespace}")
        else:
            index.delete(delete_all=True)
            print("deleted default namespace")
    except Exception as e:
        print(f"pipleine failed:{e}")
        raise
if __name__=="__main__":
    pipeline()