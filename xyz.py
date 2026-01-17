from langchain_ollama import OllamaLLM

# Inicializar modelo local
llm = OllamaLLM(model="gpt-oss:120b-cloud")  # variante leve

def main():
    print("Assistente LLM Local — escreve 'sair' para terminar.\n")

    while True:
        pergunta = input("Pergunta: ")

        if pergunta.lower() == "sair":
            print("Até à próxima!")
            break

        # Usa o método generate()
        resposta = llm.generate([pergunta])
        # O resultado é uma lista de gerações
        texto_resposta = resposta.generations[0][0].text

        print("\nResposta:", texto_resposta, "\n")

if __name__ == "__main__":
    main()
