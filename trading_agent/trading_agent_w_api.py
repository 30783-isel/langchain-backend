"""
============================================================================
🚀 BACKEND FASTAPI - AGENTE DE TRADING DE CRIPTOMOEDAS
============================================================================
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
import asyncio
import json
from datetime import datetime
import requests
from langchain_ollama import OllamaLLM
#from langchain_community.llms import Ollama
from ddgs import DDGS
import os
from CoinMarketCapClient import CoinMarketCapClient

# ============ CONFIGURAÇÃO ============

app = FastAPI(title="Crypto Trading Agent API")

# CORS para permitir React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# LLM
os.environ["OLLAMA_HOST"] = "http://localhost:11434"
llm = OllamaLLM(model="gpt-oss:120b-cloud")

# CoinMarketCap API
COINMARKETCAP_API_KEY = "ff716c6f-21b5-4f8c-850d-8c5b2792e9a2"  # ← COLOCA TUA API KEY AQUI
COINMARKETCAP_BASE_URL = "https://pro-api.coinmarketcap.com/v1"

# ============ MODELOS PYDANTIC ============

class PerguntaRequest(BaseModel):
    pergunta: str

class TradeRequest(BaseModel):
    simbolo: str
    quantidade: float
    tipo: str  # "compra" ou "venda"

class AlertaRequest(BaseModel):
    simbolo: str
    preco_alvo: float
    tipo: str  # "acima" ou "abaixo"

# ============ CARTEIRA GLOBAL ============

class CarteiraSimulada:
    def __init__(self):
        self.saldo_usd = 10000.0
        self.criptos = {}
        self.historico_transacoes = []
    
    def obter_preco_unitario(self, simbolo: str) -> float:
        """Obtém preço atual via CoinMarketCap."""
        url = f"{COINMARKETCAP_BASE_URL}/cryptocurrency/quotes/latest"
        headers = {
            'X-CMC_PRO_API_KEY': COINMARKETCAP_API_KEY,
            'Accept': 'application/json'
        }
        params = {
            'symbol': simbolo.upper(),
            'convert': 'USD'
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            data = response.json()
            
            if 'data' in data and simbolo.upper() in data['data']:
                return data['data'][simbolo.upper()]['quote']['USD']['price']
            return 0.0
        except:
            return 0.0
    
    def comprar(self, simbolo: str, quantidade: float) -> Dict:
        preco_unitario = self.obter_preco_unitario(simbolo)
        custo_total = preco_unitario * quantidade
        
        if custo_total > self.saldo_usd:
            raise HTTPException(400, f"Saldo insuficiente! Precisa ${custo_total:.2f}")
        
        self.saldo_usd -= custo_total
        self.criptos[simbolo] = self.criptos.get(simbolo, 0) + quantidade
        
        transacao = {
            "id": len(self.historico_transacoes) + 1,
            "tipo": "COMPRA",
            "simbolo": simbolo,
            "quantidade": quantidade,
            "preco_unitario": preco_unitario,
            "total": custo_total,
            "timestamp": datetime.now().isoformat()
        }
        self.historico_transacoes.append(transacao)
        
        return {
            "sucesso": True,
            "mensagem": f"Compra realizada: {quantidade} {simbolo}",
            "saldo_restante": self.saldo_usd,
            "transacao": transacao
        }
    
    def vender(self, simbolo: str, quantidade: float) -> Dict:
        if simbolo not in self.criptos or self.criptos[simbolo] < quantidade:
            raise HTTPException(400, f"Você não possui {quantidade} {simbolo}")
        
        preco_unitario = self.obter_preco_unitario(simbolo)
        valor_total = preco_unitario * quantidade
        
        self.saldo_usd += valor_total
        self.criptos[simbolo] -= quantidade
        
        if self.criptos[simbolo] == 0:
            del self.criptos[simbolo]
        
        transacao = {
            "id": len(self.historico_transacoes) + 1,
            "tipo": "VENDA",
            "simbolo": simbolo,
            "quantidade": quantidade,
            "preco_unitario": preco_unitario,
            "total": valor_total,
            "timestamp": datetime.now().isoformat()
        }
        self.historico_transacoes.append(transacao)
        
        return {
            "sucesso": True,
            "mensagem": f"Venda realizada: {quantidade} {simbolo}",
            "saldo_atual": self.saldo_usd,
            "transacao": transacao
        }
    
    def obter_portfolio(self) -> Dict:
        portfolio = []
        valor_total_criptos = 0
        
        for simbolo, qtd in self.criptos.items():
            preco = self.obter_preco_unitario(simbolo)
            valor = qtd * preco
            valor_total_criptos += valor
            portfolio.append({
                "simbolo": simbolo,
                "quantidade": qtd,
                "preco_unitario": preco,
                "valor_total": valor
            })
        
        return {
            "saldo_usd": self.saldo_usd,
            "criptos": portfolio,
            "valor_total": self.saldo_usd + valor_total_criptos,
            "lucro_prejuizo": (self.saldo_usd + valor_total_criptos) - 10000
        }

carteira = CarteiraSimulada()

# ============ SISTEMA DE ALERTAS ============

alertas_ativos = []

class GerenciadorAlertas:
    @staticmethod
    async def verificar_alertas():
        """Task em background que verifica alertas."""
        while True:
            for alerta in alertas_ativos[:]:
                preco_atual = carteira.obter_preco_unitario(alerta["simbolo"])
                
                if alerta["tipo"] == "acima" and preco_atual >= alerta["preco_alvo"]:
                    alerta["disparado"] = True
                    alerta["preco_disparado"] = preco_atual
                    print(f"🚨 ALERTA: {alerta['simbolo']} atingiu ${preco_atual}")
                
                elif alerta["tipo"] == "abaixo" and preco_atual <= alerta["preco_alvo"]:
                    alerta["disparado"] = True
                    alerta["preco_disparado"] = preco_atual
                    print(f"🚨 ALERTA: {alerta['simbolo']} caiu para ${preco_atual}")
            
            await asyncio.sleep(60)  # Verifica a cada 1 minuto

# ============ FERRAMENTAS DE TRADING ============

def obter_preco_cripto(simbolo: str) -> Dict:
    """Obtém informações detalhadas de preço via CoinMarketCap."""
    
    try:
        # Criar cliente
        client = CoinMarketCapClient(COINMARKETCAP_API_KEY)

        print(f"\nRequest_________: {simbolo}")

        return client.obter_preco_cripto(simbolo);
    
    except Exception as e:
        return {"erro": str(e)}
    
    

def analise_tecnica(simbolo: str) -> Dict:
    """Análise técnica usando dados históricos da CoinMarketCap."""
    try:
        # 1. Obter preço atual e dados básicos
        preco_atual_response = obter_preco_cripto(simbolo)
        if 'erro' in preco_atual_response:
            return preco_atual_response
        
        preco_atual = preco_atual_response['preco_usd']
        variacao_24h = preco_atual_response['variacao_24h']
        variacao_7d = preco_atual_response['variacao_7d']
        variacao_30d = preco_atual_response['variacao_30d']
        
        # 2. Calcular médias móveis estimadas (baseado em variações)
        # MA7 estimada: preço atual ajustado pela variação de 7 dias
        ma7 = preco_atual / (1 + (variacao_7d / 100))
        
        # MA30 estimada: preço atual ajustado pela variação de 30 dias
        ma30 = preco_atual / (1 + (variacao_30d / 100))
        
        # 3. Calcular RSI simplificado baseado em variações
        # RSI aproximado usando as variações percentuais
        if variacao_24h > 0:
            ganho_medio = abs(variacao_24h)
            perda_media = 0.1  # Valor mínimo para evitar divisão por zero
        else:
            ganho_medio = 0.1
            perda_media = abs(variacao_24h)
        
        rs = ganho_medio / perda_media
        rsi = 100 - (100 / (1 + rs))
        
        # 4. Determinar tendência
        if preco_atual > ma7 > ma30:
            tendencia = "ALTA"
        elif preco_atual < ma7 < ma30:
            tendencia = "BAIXA"
        else:
            tendencia = "LATERAL"
        
        # 5. Gerar sinal de compra/venda
        if rsi < 30:
            sinal = "COMPRA"
            confianca = "Alta"
        elif rsi > 70:
            sinal = "VENDA"
            confianca = "Alta"
        elif 40 < rsi < 60:
            sinal = "NEUTRO"
            confianca = "Baixa"
        else:
            sinal = "OBSERVAR"
            confianca = "Média"
        
        return {
            "simbolo": simbolo.upper(),
            "preco_atual": preco_atual,
            "ma7": ma7,
            "ma30": ma30,
            "rsi": rsi,
            "tendencia": tendencia,
            "sinal": sinal,
            "confianca": confianca,
            "variacao_24h": variacao_24h,
            "variacao_7d": variacao_7d,
            "variacao_30d": variacao_30d
        }
    
    except Exception as e:
        return {"erro": str(e)}

def buscar_noticias(query: str = "cryptocurrency") -> List[Dict]:
    """Busca notícias sobre cripto."""
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(query, max_results=5))
            return [
                {
                    "titulo": r['title'],
                    "descricao": r['body'][:200],
                    "url": r['href']
                }
                for r in resultados
            ]
    except:
        return []

# ============ AGENTE COM MEMÓRIA ============

class AgenteTradingMemoria:
    def __init__(self):
        self.historico = []
    
    def adicionar_historico(self, papel: str, mensagem: str):
        self.historico.append({
            "papel": papel,
            "mensagem": mensagem,
            "timestamp": datetime.now().isoformat()
        })
        if len(self.historico) > 20:
            self.historico = self.historico[-20:]
    
    def processar(self, pergunta: str) -> str:
        self.adicionar_historico("humano", pergunta)
        
        # Contexto do histórico
        contexto = "\n".join([
            f"{msg['papel']}: {msg['mensagem'][:100]}"
            for msg in self.historico[-4:]
        ])
        
        # Decidir ferramenta
        prompt_decisao = f"""Você é um assistente de trading.
Histórico: {contexto}

Pergunta: {pergunta}

Escolha uma ação (responda APENAS uma palavra):
- preco (para ver preço)
- analise (para análise técnica)
- noticias (para buscar notícias)
- nenhuma (para responder direto)

Ação:"""
        
        try:
            decisao = llm.invoke(prompt_decisao).strip().lower()
        except Exception as e:
            return f"Erro ao processar decisão: {str(e)}"
        
        if "preco" in decisao or "preço" in pergunta.lower():
            # Extrair símbolo
            for simbolo in ["BTC", "ETH", "SOL", "BNB", "XRP", "ADA"]:
                if simbolo in pergunta.upper():
                    dados = obter_preco_cripto(simbolo)
                    
                    # Verificar se houve erro
                    if "erro" in dados:
                        resposta = f"❌ {dados['erro']}"
                    else:
                        resposta = f"💰 Preço {simbolo}: ${dados['preco_usd']:,.2f} (variação 24h: {dados['variacao_24h']:+.2f}%)"
                    break
            else:
                resposta = "Por favor, especifique a criptomoeda (BTC, ETH, SOL, etc)"
        
        elif "analise" in decisao or "análise" in pergunta.lower():
            for simbolo in ["BTC", "ETH", "SOL", "BNB"]:
                if simbolo in pergunta.upper():
                    dados = analise_tecnica(simbolo)
                    
                    # Verificar se houve erro
                    if "erro" in dados:
                        resposta = f"❌ {dados['erro']}"
                    else:
                        resposta = f"📊 Análise {simbolo}: RSI={dados['rsi']:.1f}, Tendência={dados['tendencia']}, Sinal={dados['sinal']}"
                    break
            else:
                resposta = "Especifique a cripto para análise"
        
        elif "noticia" in decisao or "notícia" in pergunta.lower():
            noticias = buscar_noticias()
            if noticias:
                resposta = "📰 Notícias: " + "; ".join([n['titulo'][:50] for n in noticias[:3]])
            else:
                resposta = "Não foi possível buscar notícias no momento."
        
        else:
            try:
                resposta = llm.invoke(f"{contexto}\n\nPergunta: {pergunta}\n\nResposta útil:")
            except Exception as e:
                resposta = f"Erro ao gerar resposta: {str(e)}"
        
        self.adicionar_historico("assistente", resposta)
        return resposta

agente = AgenteTradingMemoria()

# ============ ENDPOINTS API ============

@app.get("/")
def root():
    return {"message": "Crypto Trading Agent API", "status": "online"}

@app.get("/api/precos")
def listar_precos():
    """Lista preços das principais criptos."""
    simbolos = ["BTC", "ETH", "SOL", "BNB", "XRP", "ADA"]
    return [obter_preco_cripto(s) for s in simbolos]

@app.get("/api/preco/{simbolo}")
def obter_preco(simbolo: str):
    """Obtém preço de uma cripto específica."""
    return obter_preco_cripto(simbolo)

@app.get("/api/analise/{simbolo}")
def obter_analise(simbolo: str):
    """Análise técnica de uma cripto."""
    return analise_tecnica(simbolo)

@app.get("/api/noticias")
def obter_noticias(query: str = "cryptocurrency"):
    """Busca notícias."""
    return buscar_noticias(query)

@app.get("/api/portfolio")
def obter_portfolio():
    """Retorna portfolio atual."""
    return carteira.obter_portfolio()

@app.get("/api/transacoes")
def listar_transacoes():
    """Lista histórico de transações."""
    return carteira.historico_transacoes

@app.post("/api/trade")
def executar_trade(trade: TradeRequest):
    """Executa uma compra ou venda."""
    if trade.tipo.lower() == "compra":
        return carteira.comprar(trade.simbolo, trade.quantidade)
    elif trade.tipo.lower() == "venda":
        return carteira.vender(trade.simbolo, trade.quantidade)
    else:
        raise HTTPException(400, "Tipo inválido. Use 'compra' ou 'venda'")

@app.post("/api/alerta")
def criar_alerta(alerta: AlertaRequest):
    """Cria um alerta de preço."""
    novo_alerta = {
        "id": len(alertas_ativos) + 1,
        "simbolo": alerta.simbolo,
        "preco_alvo": alerta.preco_alvo,
        "tipo": alerta.tipo,
        "disparado": False,
        "criado_em": datetime.now().isoformat()
    }
    alertas_ativos.append(novo_alerta)
    return {"sucesso": True, "alerta": novo_alerta}

@app.get("/api/alertas")
def listar_alertas():
    """Lista alertas ativos."""
    return alertas_ativos

@app.delete("/api/alerta/{alerta_id}")
def remover_alerta(alerta_id: int):
    """Remove um alerta."""
    global alertas_ativos
    alertas_ativos = [a for a in alertas_ativos if a["id"] != alerta_id]
    return {"sucesso": True}

@app.post("/api/chat")
def chat(request: PerguntaRequest):
    """Chat com o agente."""
    try:
        resposta = agente.processar(request.pergunta)
        return {"resposta": resposta, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        return {
            "resposta": f"❌ Erro ao processar pergunta: {str(e)}",
            "timestamp": datetime.now().isoformat(),
            "erro": True
        }

@app.get("/api/historico")
def obter_historico():
    """Retorna histórico de chat."""
    return agente.historico

@app.delete("/api/historico")
def limpar_historico():
    """Limpa histórico de chat."""
    agente.historico = []
    return {"sucesso": True}

# ============ WEBSOCKET PARA ATUALIZAÇÕES EM TEMPO REAL ============

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Envia atualizações de preços a cada 30s
            precos = [obter_preco_cripto(s) for s in ["BTC", "ETH", "SOL"]]
            await websocket.send_json({
                "tipo": "preco_update",
                "dados": precos,
                "timestamp": datetime.now().isoformat()
            })
            await asyncio.sleep(30)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# ============ STARTUP ============

@app.on_event("startup")
async def startup_event():
    """Inicia task de verificação de alertas."""
    asyncio.create_task(GerenciadorAlertas.verificar_alertas())
    print("✅ API iniciada!")
    print("📊 Documentação: http://localhost:8000/docs")

# ============ EXECUTAR ============
# uvicorn main:app --reload --port 8000


# ============ EXECUTAR ============
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "trading_agent_w_api:app",  # módulo:app
        host="0.0.0.0",
        port=8000,
        reload=True,  # Auto-reload quando código muda
        log_level="debug"  # Logs detalhados
    )