from langchain_ollama import OllamaLLM
from duckduckgo_search import DDGS
from langchain_core.messages import HumanMessage, AIMessage
import os

# Configurar Ollama
os.environ["OLLAMA_HOST"] = "http://localhost:11434"

# LLM
llm = OllamaLLM(model="gpt-oss:120b-cloud")
print("✅ Ollama conectado!\n")

# ============ FERRAMENTAS ============

def pesquisa_web(query: str) -> str:
    """Pesquisa na internet usando DuckDuckGo."""
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(query, max_results=3))
            if not resultados:
                return "Nenhum resultado encontrado."
            texto = "\n".join([f"- {r['title']}: {r['body']}" for r in resultados])
            return texto
    except Exception as e:
        return f"Erro na pesquisa: {str(e)}"

def calculadora(expressao: str) -> str:
    """Calcula expressões matemáticas."""
    try:
        resultado = eval(expressao.strip())
        return str(resultado)
    except Exception as e:
        return f"Erro no cálculo: {str(e)}"

def salvar_nota(conteudo: str) -> str:
    """Salva uma nota num ficheiro."""
    try:
        with open("notas.txt", "a", encoding="utf-8") as f:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"\n[{timestamp}] {conteudo}\n")
        return "Nota guardada com sucesso!"
    except Exception as e:
        return f"Erro ao guardar nota: {str(e)}"

# Dicionário de ferramentas
FERRAMENTAS = {
    "pesquisa_web": {
        "funcao": pesquisa_web,
        "descricao": "Pesquisa informações atuais na internet"
    },
    "calculadora": {
        "funcao": calculadora,
        "descricao": "Faz cálculos matemáticos"
    },
    "salvar_nota": {
        "funcao": salvar_nota,
        "descricao": "Guarda notas/informações importantes"
    }
}

print("✅ Ferramentas carregadas: pesquisa_web, calculadora, salvar_nota\n")

# ============ AGENTE COM MEMÓRIA ============

class AgenteComMemoria:
    def __init__(self, llm, ferramentas, max_historico=10):
        self.llm = llm
        self.ferramentas = ferramentas
        self.historico = []  # Memória da conversação
        self.max_historico = max_historico
    
    def adicionar_ao_historico(self, papel: str, mensagem: str):
        """Adiciona mensagem ao histórico."""
        self.historico.append({"papel": papel, "mensagem": mensagem})
        # Limita o tamanho do histórico
        if len(self.historico) > self.max_historico * 2:
            self.historico = self.historico[-self.max_historico * 2:]
    
    def obter_contexto_historico(self) -> str:
        """Formata o histórico para o prompt."""
        if not self.historico:
            return ""
        
        contexto = "\n\nHistórico da conversa:\n"
        for msg in self.historico[-6:]:  # Últimas 6 mensagens
            papel = "Utilizador" if msg["papel"] == "humano" else "Assistente"
            contexto += f"{papel}: {msg['mensagem']}\n"
        return contexto
    
    def processar(self, pergunta: str) -> str:
        """Processa a pergunta com acesso a ferramentas e memória."""
        
        # Adicionar pergunta ao histórico
        self.adicionar_ao_historico("humano", pergunta)
        
        # Criar descrição das ferramentas
        descricao_ferramentas = "\n".join([
            f"- {nome}: {info['descricao']}"
            for nome, info in self.ferramentas.items()
        ])
        
        # Passo 1: Decidir se precisa de ferramentas
        contexto = self.obter_contexto_historico()
        
        prompt_decisao = f"""Você é um assistente útil com acesso a ferramentas.
{contexto}

Ferramentas disponíveis:
{descricao_ferramentas}

Nova pergunta: {pergunta}

Precisa usar alguma ferramenta? Responda APENAS com o nome da ferramenta OU "nenhuma".
Exemplos: "pesquisa_web", "calculadora", "salvar_nota", "nenhuma" """
        
        decisao = self.llm.invoke(prompt_decisao).strip().lower()
        print(f"🤔 Decisão: {decisao}")
        
        # Passo 2: Usar ferramenta se necessário
        if decisao in self.ferramentas:
            # Extrair input para a ferramenta
            prompt_input = f"""Extraia APENAS o input necessário para a ferramenta {decisao}.

Pergunta: {pergunta}

Input (seja conciso):"""
            
            input_ferramenta = self.llm.invoke(prompt_input).strip()
            print(f"🔧 Usando {decisao} com input: {input_ferramenta}")
            
            # Executar ferramenta
            resultado_ferramenta = self.ferramentas[decisao]["funcao"](input_ferramenta)
            print(f"✅ Resultado: {resultado_ferramenta[:100]}...")
            
            # Gerar resposta final com o resultado
            prompt_final = f"""{contexto}

Nova pergunta: {pergunta}

Resultado da ferramenta {decisao}:
{resultado_ferramenta}

Responda de forma útil e conversacional:"""
            
            resposta = self.llm.invoke(prompt_final)
        else:
            # Responder sem ferramentas
            print(f"🧠 Respondendo sem ferramentas...")
            prompt_resposta = f"""{contexto}

Nova pergunta: {pergunta}

Responda de forma útil e conversacional:"""
            
            resposta = self.llm.invoke(prompt_resposta)
        
        # Adicionar resposta ao histórico
        self.adicionar_ao_historico("assistente", resposta)
        
        return resposta

# ============ MAIN ============

def main():
    print("="*80)
    print("🤖 Agente Inteligente com Memória e Ferramentas")
    print("="*80)
    print("\nComandos especiais:")
    print("  'sair' - Terminar")
    print("  'limpar' - Limpar histórico de conversação")
    print("  'historico' - Ver histórico completo")
    print("="*80 + "\n")
    
    agente = AgenteComMemoria(llm, FERRAMENTAS)
    
    while True:
        try:
            pergunta = input("💬 Você: ")
            
            if pergunta.lower() == "sair":
                print("\n👋 Até à próxima!")
                break
            
            if pergunta.lower() == "limpar":
                agente.historico = []
                print("\n🗑️ Histórico limpo!\n")
                continue
            
            if pergunta.lower() == "historico":
                print("\n📜 Histórico:")
                for msg in agente.historico:
                    papel = "Você" if msg["papel"] == "humano" else "Agente"
                    print(f"  {papel}: {msg['mensagem']}")
                print()
                continue
            
            print()
            resposta = agente.processar(pergunta)
            print(f"\n🤖 Agente: {resposta}\n")
            print("-" * 80)
            
        except KeyboardInterrupt:
            print("\n\n👋 Interrompido. Até à próxima!")
            break
        except Exception as e:
            print(f"\n❌ Erro: {e}\n")

if __name__ == "__main__":
    main()



"""
============================================================================
🎯 O QUE ESTE CÓDIGO ENSINA

1. MÚLTIPLAS FERRAMENTAS
   - Pesquisa web
   - Calculadora
   - Salvar notas (persiste dados)

2. MEMÓRIA DE CONVERSAÇÃO
   - Guarda histórico de perguntas/respostas
   - Permite conversas contextuais
   - Exemplo: "Qual a capital de França?" → "E a população?" 
     (sabe que é sobre França)

3. CLASSE PARA ORGANIZAR O AGENTE
   - Código mais estruturado e reutilizável
   - Fácil adicionar novas features

4. COMANDOS ESPECIAIS
   - 'limpar' - reset da memória
   - 'historico' - ver conversas anteriores

🧪 TESTA COM ESTAS PERGUNTAS SEQUENCIAIS:
   1. "Quanto é 15 * 8?"
   2. "E se somar 10?" ← usa memória!
   3. "Guarda essa informação" ← usa ferramenta salvar_nota
   4. "Qual o preço do Bitcoin hoje?" ← usa pesquisa_web
============================================================================
"""
