from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings

import os

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

embeddings = OpenAIEmbeddings(pi_key=OPENAI_API_KEY)

db = FAISS.from_texts(["Python é uma linguagem de programação de alto nível criada por Guido van Rossum em 1991."], embeddings)

print(db)