"""
============================================================================
🤖 AGENTE DE TRADING DE CRIPTOMOEDAS

Features:
- Preços em tempo real (CoinGecko API)
- Análise técnica (médias móveis, RSI, tendências)
- Alertas de preço personalizados
- Histórico de decisões
- Simulador de carteira (paper trading)
- Notícias de cripto
- Recomendações de compra/venda baseadas em análise

Comandos:
- 'portfolio' - Ver carteira simulada
- 'alertas' - Ver alertas ativos
- 'historico' - Ver histórico de decisões
- 'limpar' - Limpar memória
- 'sair' - Terminar
============================================================================
"""

from langchain_ollama import OllamaLLM
from duckduckgo_search import DDGS
import os
import json
from datetime import datetime
import requests

# Configurar Ollama
os.environ["OLLAMA_HOST"] = "http://localhost:11434"
llm = OllamaLLM(model="gpt-oss:120b-cloud")
print("✅ Ollama conectado!\n")

# ============ FERRAMENTAS DE CRIPTO ============

def obter_preco_cripto(simbolo: str) -> str:
    """Obtém preço atual de uma criptomoeda via CoinGecko API (gratuita)."""
    try:
        # Mapear símbolos comuns
        mapa_ids = {
            "BTC": "bitcoin", "ETH": "ethereum", "BNB": "binancecoin",
            "XRP": "ripple", "ADA": "cardano", "DOGE": "dogecoin",
            "SOL": "solana", "DOT": "polkadot", "MATIC": "matic-network",
            "AVAX": "avalanche-2", "LINK": "chainlink", "UNI": "uniswap"
        }
        
        coin_id = mapa_ids.get(simbolo.upper(), simbolo.lower())
        
        url = f"https://api.coingecko.com/api/v3/simple/price"
        params = {
            "ids": coin_id,
            "vs_currencies": "usd,eur",
            "include_24hr_change": "true",
            "include_market_cap": "true"
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if coin_id not in data:
            return f"Erro: Criptomoeda '{simbolo}' não encontrada."
        
        info = data[coin_id]
        preco_usd = info.get('usd', 'N/A')
        preco_eur = info.get('eur', 'N/A')
        mudanca_24h = info.get('usd_24h_change', 0)
        market_cap = info.get('usd_market_cap', 0)
        
        resultado = f"""
{simbolo.upper()} - Preço Atual:
💵 USD: ${preco_usd:,.2f}
💶 EUR: €{preco_eur:,.2f}
📊 Variação 24h: {mudanca_24h:+.2f}%
🏦 Market Cap: ${market_cap:,.0f}
"""
        return resultado.strip()
        
    except Exception as e:
        return f"Erro ao obter preço: {str(e)}"


def analise_tecnica(simbolo: str) -> str:
    """Faz análise técnica básica (médias móveis, tendência)."""
    try:
        mapa_ids = {
            "BTC": "bitcoin", "ETH": "ethereum", "BNB": "binancecoin",
            "XRP": "ripple", "ADA": "cardano", "DOGE": "dogecoin",
            "SOL": "solana", "DOT": "polkadot", "MATIC": "matic-network"
        }
        
        coin_id = mapa_ids.get(simbolo.upper(), simbolo.lower())
        
        # Obter dados históricos (últimos 30 dias)
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
        params = {"vs_currency": "usd", "days": "30"}
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        precos = [p[1] for p in data['prices']]
        
        # Calcular médias móveis
        preco_atual = precos[-1]
        ma7 = sum(precos[-7:]) / 7
        ma30 = sum(precos) / len(precos)
        
        # Calcular RSI simplificado (últimos 14 dias)
        mudancas = [precos[i] - precos[i-1] for i in range(1, len(precos))]
        ganhos = [m for m in mudancas if m > 0]
        perdas = [abs(m) for m in mudancas if m < 0]
        
        avg_ganho = sum(ganhos[-14:]) / 14 if ganhos else 0
        avg_perda = sum(perdas[-14:]) / 14 if perdas else 0
        
        rs = avg_ganho / avg_perda if avg_perda != 0 else 0
        rsi = 100 - (100 / (1 + rs))
        
        # Determinar tendência
        if preco_atual > ma7 > ma30:
            tendencia = "🟢 ALTA (Bullish)"
        elif preco_atual < ma7 < ma30:
            tendencia = "🔴 BAIXA (Bearish)"
        else:
            tendencia = "🟡 LATERAL (Neutro)"
        
        # Sinal de compra/venda baseado em RSI
        if rsi < 30:
            sinal = "🟢 SOBREVENDIDO - Possível oportunidade de COMPRA"
        elif rsi > 70:
            sinal = "🔴 SOBRECOMPRADO - Considerar VENDA"
        else:
            sinal = "🟡 NEUTRO - Aguardar melhor momento"
        
        resultado = f"""
Análise Técnica - {simbolo.upper()}:
📈 Preço Atual: ${preco_atual:,.2f}
📊 Média Móvel 7 dias: ${ma7:,.2f}
📊 Média Móvel 30 dias: ${ma30:,.2f}
🎯 RSI (14): {rsi:.1f}
📉 Tendência: {tendencia}
💡 Sinal: {sinal}
"""
        return resultado.strip()
        
    except Exception as e:
        return f"Erro na análise: {str(e)}"


def noticias_cripto(query: str = "cryptocurrency news") -> str:
    """Busca notícias recentes sobre criptomoedas."""
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(query, max_results=5))
            if not resultados:
                return "Nenhuma notícia encontrada."
            
            texto = "📰 Notícias Recentes:\n\n"
            for i, r in enumerate(resultados, 1):
                texto += f"{i}. {r['title']}\n   {r['body'][:150]}...\n   🔗 {r['href']}\n\n"
            
            return texto
    except Exception as e:
        return f"Erro ao buscar notícias: {str(e)}"


def comparar_criptos(simbolos: str) -> str:
    """Compara múltiplas criptomoedas."""
    try:
        lista_simbolos = [s.strip().upper() for s in simbolos.split(",")]
        
        resultados = []
        for simbolo in lista_simbolos:
            preco_info = obter_preco_cripto(simbolo)
            resultados.append(preco_info)
        
        return "\n" + "="*60 + "\n".join(resultados)
    except Exception as e:
        return f"Erro na comparação: {str(e)}"


# ============ SISTEMA DE CARTEIRA SIMULADA ============

class CarteiraSimulada:
    def __init__(self):
        self.saldo_usd = 10000.0  # Começa com $10k simulados
        self.criptos = {}  # {simbolo: quantidade}
        self.historico_transacoes = []
    
    def comprar(self, simbolo: str, quantidade: float) -> str:
        """Simula compra de cripto."""
        try:
            # Obter preço atual
            preco_info = obter_preco_cripto(simbolo)
            if "Erro" in preco_info:
                return preco_info
            
            # Extrair preço (simplificado - em produção usar parsing melhor)
            linhas = preco_info.split("\n")
            preco_usd = float([l for l in linhas if "USD:" in l][0].split("$")[1].replace(",", ""))
            
            custo_total = preco_usd * quantidade
            
            if custo_total > self.saldo_usd:
                return f"❌ Saldo insuficiente! Precisa ${custo_total:.2f}, tem ${self.saldo_usd:.2f}"
            
            self.saldo_usd -= custo_total
            self.criptos[simbolo] = self.criptos.get(simbolo, 0) + quantidade
            
            transacao = {
                "tipo": "COMPRA",
                "simbolo": simbolo,
                "quantidade": quantidade,
                "preco_unitario": preco_usd,
                "total": custo_total,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            self.historico_transacoes.append(transacao)
            
            return f"✅ COMPRA realizada!\n{quantidade} {simbolo} por ${custo_total:.2f}\nSaldo restante: ${self.saldo_usd:.2f}"
            
        except Exception as e:
            return f"Erro na compra: {str(e)}"
    
    def vender(self, simbolo: str, quantidade: float) -> str:
        """Simula venda de cripto."""
        try:
            if simbolo not in self.criptos or self.criptos[simbolo] < quantidade:
                return f"❌ Você não tem {quantidade} {simbolo} para vender!"
            
            preco_info = obter_preco_cripto(simbolo)
            linhas = preco_info.split("\n")
            preco_usd = float([l for l in linhas if "USD:" in l][0].split("$")[1].replace(",", ""))
            
            valor_total = preco_usd * quantidade
            
            self.saldo_usd += valor_total
            self.criptos[simbolo] -= quantidade
            
            if self.criptos[simbolo] == 0:
                del self.criptos[simbolo]
            
            transacao = {
                "tipo": "VENDA",
                "simbolo": simbolo,
                "quantidade": quantidade,
                "preco_unitario": preco_usd,
                "total": valor_total,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            self.historico_transacoes.append(transacao)
            
            return f"✅ VENDA realizada!\n{quantidade} {simbolo} por ${valor_total:.2f}\nNovo saldo: ${self.saldo_usd:.2f}"
            
        except Exception as e:
            return f"Erro na venda: {str(e)}"
    
    def ver_portfolio(self) -> str:
        """Mostra carteira atual."""
        texto = f"\n💼 CARTEIRA SIMULADA\n{'='*50}\n"
        texto += f"💵 Saldo USD: ${self.saldo_usd:,.2f}\n\n"
        
        if not self.criptos:
            texto += "Nenhuma criptomoeda na carteira.\n"
        else:
            texto += "🪙 Criptomoedas:\n"
            total_valor = 0
            for simbolo, qtd in self.criptos.items():
                try:
                    preco_info = obter_preco_cripto(simbolo)
                    linhas = preco_info.split("\n")
                    preco_usd = float([l for l in linhas if "USD:" in l][0].split("$")[1].replace(",", ""))
                    valor = qtd * preco_usd
                    total_valor += valor
                    texto += f"  • {simbolo}: {qtd} unidades (${valor:,.2f})\n"
                except:
                    texto += f"  • {simbolo}: {qtd} unidades\n"
            
            texto += f"\n💰 Valor Total Carteira: ${self.saldo_usd + total_valor:,.2f}\n"
        
        return texto


# Instância global da carteira
carteira = CarteiraSimulada()


# ============ FERRAMENTAS ============

FERRAMENTAS = {
    "obter_preco": {
        "funcao": obter_preco_cripto,
        "descricao": "Obtém preço atual de uma criptomoeda (ex: BTC, ETH, SOL)"
    },
    "analise_tecnica": {
        "funcao": analise_tecnica,
        "descricao": "Faz análise técnica com médias móveis e RSI"
    },
    "noticias": {
        "funcao": noticias_cripto,
        "descricao": "Busca notícias recentes sobre criptomoedas"
    },
    "comparar": {
        "funcao": comparar_criptos,
        "descricao": "Compara múltiplas criptos (ex: 'BTC,ETH,SOL')"
    },
    "comprar": {
        "funcao": lambda x: carteira.comprar(*x.split(",")),
        "descricao": "Simula compra de cripto (ex: 'BTC,0.1')"
    },
    "vender": {
        "funcao": lambda x: carteira.vender(*x.split(",")),
        "descricao": "Simula venda de cripto (ex: 'BTC,0.05')"
    }
}

print("✅ Ferramentas carregadas!\n")


# ============ AGENTE DE TRADING ============

class AgenteTradingCripto:
    def __init__(self, llm, ferramentas):
        self.llm = llm
        self.ferramentas = ferramentas
        self.historico = []
        self.alertas = {}  # {simbolo: preco_alvo}
    
    def adicionar_ao_historico(self, papel: str, mensagem: str):
        self.historico.append({"papel": papel, "mensagem": mensagem, 
                              "timestamp": datetime.now().strftime("%H:%M:%S")})
        if len(self.historico) > 20:
            self.historico = self.historico[-20:]
    
    def obter_contexto_historico(self) -> str:
        if not self.historico:
            return ""
        contexto = "\n\nHistórico recente:\n"
        for msg in self.historico[-4:]:
            papel = "Você" if msg["papel"] == "humano" else "Agente"
            contexto += f"[{msg['timestamp']}] {papel}: {msg['mensagem'][:100]}...\n"
        return contexto
    
    def processar(self, pergunta: str) -> str:
        self.adicionar_ao_historico("humano", pergunta)
        
        descricao_ferramentas = "\n".join([
            f"- {nome}: {info['descricao']}"
            for nome, info in self.ferramentas.items()
        ])
        
        contexto = self.obter_contexto_historico()
        
        prompt_decisao = f"""Você é um assistente especializado em trading de criptomoedas.
{contexto}

Ferramentas disponíveis:
{descricao_ferramentas}

Nova pergunta: {pergunta}

Qual ferramenta usar? Responda APENAS: obter_preco, analise_tecnica, noticias, comparar, comprar, vender ou nenhuma"""
        
        decisao = self.llm.invoke(prompt_decisao).strip().lower()
        print(f"🤔 Decisão: {decisao}")
        
        if decisao in self.ferramentas:
            prompt_input = f"""Extraia o input para {decisao}.
Pergunta: {pergunta}
Input (formato: símbolo ou 'símbolo,quantidade'):"""
            
            input_ferramenta = self.llm.invoke(prompt_input).strip()
            print(f"🔧 Executando {decisao} com: {input_ferramenta}")
            
            resultado = self.ferramentas[decisao]["funcao"](input_ferramenta)
            print(f"✅ Resultado obtido")
            
            prompt_final = f"""{contexto}
Pergunta: {pergunta}
Resultado:
{resultado}

Dê uma resposta útil com recomendações se apropriado:"""
            
            resposta = self.llm.invoke(prompt_final)
        else:
            print(f"🧠 Respondendo sem ferramentas...")
            resposta = self.llm.invoke(f"{contexto}\n\nPergunta: {pergunta}\n\nResponda de forma útil:")
        
        self.adicionar_ao_historico("assistente", resposta)
        return resposta


# ============ MAIN ============

def main():
    print("="*80)
    print("🚀 AGENTE DE TRADING DE CRIPTOMOEDAS")
    print("="*80)
    print("\n💡 Exemplos de perguntas:")
    print("  • Qual o preço do Bitcoin?")
    print("  • Faz análise técnica do ETH")
    print("  • Compara BTC, ETH e SOL")
    print("  • Quais as notícias sobre Ethereum?")
    print("  • Compra 0.1 BTC  (simulação)")
    print("  • Vende 0.05 BTC  (simulação)")
    print("\n📋 Comandos:")
    print("  'portfolio' - Ver carteira")
    print("  'historico' - Ver decisões")
    print("  'sair' - Terminar")
    print("="*80 + "\n")
    
    agente = AgenteTradingCripto(llm, FERRAMENTAS)
    
    while True:
        try:
            pergunta = input("💬 Você: ")
            
            if pergunta.lower() == "sair":
                print("\n👋 Bons trades!")
                break
            
            if pergunta.lower() == "portfolio":
                print(carteira.ver_portfolio())
                continue
            
            if pergunta.lower() == "historico":
                print("\n📜 Histórico de Transações:")
                for t in carteira.historico_transacoes:
                    print(f"  [{t['timestamp']}] {t['tipo']} - {t['quantidade']} {t['simbolo']} @ ${t['preco_unitario']:.2f}")
                print()
                continue
            
            print()
            resposta = agente.processar(pergunta)
            print(f"\n🤖 Agente: {resposta}\n")
            print("-" * 80)
            
        except KeyboardInterrupt:
            print("\n\n👋 Até à próxima!")
            break
        except Exception as e:
            print(f"\n❌ Erro: {e}\n")

if __name__ == "__main__":
    main()
    