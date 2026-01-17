from langchain_ollama import OllamaLLM
from duckduckgo_search import DDGS
import os

# Configurar timeout para Ollama
os.environ["OLLAMA_HOST"] = "http://localhost:11434"

# 1️⃣ LLM local
try:
    llm = OllamaLLM(model="gpt-oss:120b-cloud")
    print("🔧 Testando conexão com Ollama...")
    llm.invoke("teste")
    print("✅ Ollama conectado!\n")
except Exception as e:
    print(f"❌ Erro ao conectar com Ollama: {e}")
    print("Certifique-se que o Ollama está rodando: ollama serve")
    exit(1)

# 2️⃣ Ferramenta de pesquisa (usando DDGS diretamente)
def pesquisa_web(query: str) -> str:
    """Pesquisa na internet usando DuckDuckGo."""
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(query, max_results=5))
            if not resultados:
                return "Nenhum resultado encontrado."
            
            texto = "\n\n".join([
                f"Título: {r['title']}\nDescrição: {r['body']}\nFonte: {r['href']}"
                for r in resultados
            ])
            return texto
    except Exception as e:
        return f"Erro na pesquisa: {str(e)}"

print("✅ DuckDuckGo configurado!\n")

# 3️⃣ Agente manual simples
def agente_com_pesquisa(pergunta: str) -> str:
    prompt_decisao = f"""Você é um assistente útil. Analise esta pergunta:

Pergunta: {pergunta}

Você precisa pesquisar na web para responder? Responda apenas SIM ou NÃO.
Se a pergunta for sobre eventos atuais, notícias, preços, ou informações que mudam frequentemente, responda SIM.
Se você já sabe a resposta, responda NÃO.

Resposta:"""
    
    try:
        decisao = llm.invoke(prompt_decisao).strip().upper()
        print(f"🤔 Precisa pesquisar? {decisao}")
    except Exception as e:
        print(f"❌ Erro ao consultar LLM: {e}")
        return "Erro ao processar a pergunta."
    
    if "SIM" in decisao:
        prompt_query = f"""Extraia os termos-chave para pesquisar na web sobre: {pergunta}
        
Responda APENAS com os termos de pesquisa, sem explicações.
Exemplo: "preço bitcoin hoje" """
        
        query = llm.invoke(prompt_query).strip()
        print(f"🔍 Pesquisando: {query}")
        
        resultados = pesquisa_web(query)
        print(f"📄 Resultados obtidos\n")
        
        prompt_final = f"""Com base nos resultados da pesquisa, responda a pergunta do usuário.

Pergunta: {pergunta}

Resultados da pesquisa:
{resultados}

Resposta (seja conciso e útil):"""
        
        return llm.invoke(prompt_final)
    else:
        print(f"🧠 Respondendo sem pesquisa...")
        return llm.invoke(f"Responda de forma útil e informativa: {pergunta}")

def main():
    print("="*80)
    print("Agente Inteligente (LLM + Pesquisa Web)")
    print("Escreve 'sair' para terminar.")
    print("="*80 + "\n")
    
    while True:
        try:
            pergunta = input("Pergunta: ")
            if pergunta.lower() == "sair":
                print("Até à próxima!")
                break
            
            print()
            resposta = agente_com_pesquisa(pergunta)
            print("\n✅ Resposta:", resposta, "\n")
            print("-" * 80)
        except KeyboardInterrupt:
            print("\n\nInterrompido pelo usuário. Até à próxima!")
            break
        except Exception as e:
            print(f"\n❌ Erro: {e}\n")
            print("-" * 80)

if __name__ == "__main__":
    main()