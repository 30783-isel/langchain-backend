from langchain_community.llms import Ollama
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Inicializar o modelo local
llm = Ollama(model="gpt-oss:120b-cloud")

# Carregar e dividir documentos
with open("documento.txt", "r", encoding="utf-8") as f:
    texto = f.read()

splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=50)
docs = splitter.split_text(texto)

# Criar embeddings
embeddings = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")
vetores = FAISS.from_texts(docs, embeddings)

def main():
    print("Chat com Documentos — escreve 'sair' para terminar.\n")

    while True:
        pergunta = input("Pergunta: ")
        if pergunta.lower() == "sair":
            print("Até à próxima!")
            break

        # Pesquisa nos documentos
        resultados = vetores.similarity_search(pergunta, k=2)
        contexto = " ".join([r.page_content for r in resultados])

        # Cria prompt com contexto
        prompt = f"Responde à pergunta baseada neste texto:\n{contexto}\nPergunta: {pergunta}"

        resposta = llm.invoke(prompt)
        print("\nResposta:", resposta, "\n")

if __name__ == "__main__":
    main()
