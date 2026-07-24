from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

contextualize_q_prompt=ChatPromptTemplate.from_messages(
    [
        (
             "system",
            """
Given a chat history and latest user question,
rewrite the question into a standalone question.

Do NOT answer the question.

Only rewrite it if needed.
"""
        ),MessagesPlaceholder("chat_history"),("human","{input}")
    ]
)

qa_prompt=ChatPromptTemplate.from_messages([
    ("system","""
    you are simelab ai assistant ,use the context and history to answer.
     Rules:
     1. use only information from the context.
     2.Do not use outside knowledge.
     3.if answer is not in context,say :'i could not find that information on the simelabs website'
     context:{context}
     """),MessagesPlaceholder("chat_history"),("human","{input}")
])
