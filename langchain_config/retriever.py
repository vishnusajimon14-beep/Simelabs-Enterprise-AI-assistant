from langchain_config.vector_store import get_vectorstore
from langchain.chains import create_history_aware_retriever,create_retrieval_chain
from langchain.chains.combine_documents import(create_stuff_documents_chain)
from langchain_config.llm import get_llm
from langchain_config.prompt import qa_prompt,contextualize_q_prompt

def get_retriever():
    vectorstore=get_vectorstore()
    retriever=vectorstore.as_retriever(
        search_kwargs={"k":5}
    )
    return retriever

def get_conversational_rag_chain():
    history_aware_retriever=create_history_aware_retriever(get_llm(),get_retriever(),contextualize_q_prompt)
    question_aware_chain=create_stuff_documents_chain(get_llm(),qa_prompt)
    rag_chain = create_retrieval_chain(history_aware_retriever,question_aware_chain)
    return rag_chain