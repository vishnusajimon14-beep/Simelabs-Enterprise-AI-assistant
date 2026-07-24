from sitemap_ingestion import ingestion
from extract_content import extract
from pipeline import pipeline
import sys

def updated_pipeline():
    ingestion()
    extract()
    pipeline()
    return True
if __name__=="__main__":
    try:
        sucess=updated_pipeline()
        if sucess:
            print("succesfully added data to pinecone")
            sys.exit(0)
    except Exception as e:
        print("pipleine broke retrying to add the content to pinecone")
        sys.exit(1)