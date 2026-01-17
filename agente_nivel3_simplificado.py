from langchain_community.llms import Ollama
import re

# Calculadora manual simples
def calculadora_manual(expressao: str) -> str:
    try:
        resultado = eval(expressao.strip())
        return str(resultado)
    except Exception as e:
        return f"Erro: {str(e)}"

# LLM
llm = Ollama(model="gpt-oss:120b-cloud")

# Sistema simples de agente
def agente_simples(pergunta: str):
    print(f"\n🤔 Pergunta: {pergunta}")
    
    # Detecta se é cálculo
    if any(palavra in pergunta.lower() for palavra in ['quanto', 'calcul', 'soma', 'mult']):
        # Extrai números e operação
        expressao = re.search(r'(\d+\s*[\+\-\*/]\s*\d+)', pergunta)
        if expressao:
            print(f"🔧 Usando Calculadora...")
            resultado = calculadora_manual(expressao.group(1))
            return f"O resultado de {expressao.group(1)} é {resultado}"
    
    # Se não for cálculo, pergunta ao LLM
    print(f"🧠 Usando LLM...")
    return llm.invoke(pergunta)

# Teste
print("\n" + "="*50)
resposta = agente_simples("Quanto é 5 + 7?")
print(f"\n✅ Resposta: {resposta}")
print("="*50)

# Outros testes
print("\n" + "="*50)
resposta2 = agente_simples("Qual é a capital do Brasil?")
print(f"\n✅ Resposta: {resposta2}")
print("="*50)