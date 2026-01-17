from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import requests


@dataclass
class QuoteData:
    """Dados de cotação em USD."""
    price: float
    volume_24h: float
    volume_change_24h: float
    percent_change_1h: float
    percent_change_24h: float
    percent_change_7d: float
    percent_change_30d: float
    percent_change_60d: Optional[float] = None
    percent_change_90d: Optional[float] = None
    market_cap: float = 0.0
    market_cap_dominance: float = 0.0
    fully_diluted_market_cap: float = 0.0
    last_updated: str = ""


@dataclass
class Platform:
    """Informação sobre a plataforma da criptomoeda."""
    id: int
    name: str
    symbol: str
    slug: str
    token_address: str


@dataclass
class CryptoData:
    """Dados completos de uma criptomoeda."""
    id: int
    name: str
    symbol: str
    slug: str
    cmc_rank: int
    circulating_supply: float
    total_supply: float
    max_supply: Optional[float]
    infinite_supply: bool
    quote_usd: QuoteData
    num_market_pairs: int = 0
    date_added: str = ""
    tags: List[str] = field(default_factory=list)
    platform: Optional[Platform] = None
    minted_market_cap: Optional[float] = None
    last_updated: str = ""


@dataclass
class CryptoCache:
    """Cache completo das top 100 criptomoedas."""
    timestamp: datetime
    total_count: int
    cryptos: Dict[str, CryptoData]
    cryptos_list: List[CryptoData]


class CoinMarketCapClient:
    """Cliente para interação com a API do CoinMarketCap."""
    
    def __init__(self, api_key: str, base_url: str = "https://pro-api.coinmarketcap.com/v1"):
        self.api_key = api_key
        self.base_url = base_url
        self.cache: Optional[CryptoCache] = None
    
    def _fazer_requisicao(self, endpoint: str, params: Dict) -> Dict:
        """Faz requisição à API."""
        url = f"{self.base_url}{endpoint}"
        headers = {
            'X-CMC_PRO_API_KEY': self.api_key,
            'Accept': 'application/json'
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    
    def _parse_quote_data(self, quote_dict: Dict) -> QuoteData:
        """Converte dados de cotação para objeto QuoteData."""
        return QuoteData(
            price=quote_dict['price'],
            volume_24h=quote_dict['volume_24h'],
            volume_change_24h=quote_dict['volume_change_24h'],
            percent_change_1h=quote_dict['percent_change_1h'],
            percent_change_24h=quote_dict['percent_change_24h'],
            percent_change_7d=quote_dict['percent_change_7d'],
            percent_change_30d=quote_dict['percent_change_30d'],
            percent_change_60d=quote_dict.get('percent_change_60d'),
            percent_change_90d=quote_dict.get('percent_change_90d'),
            market_cap=quote_dict['market_cap'],
            market_cap_dominance=quote_dict['market_cap_dominance'],
            fully_diluted_market_cap=quote_dict['fully_diluted_market_cap'],
            last_updated=quote_dict['last_updated']
        )
    
    def _parse_platform(self, platform_dict: Optional[Dict]) -> Optional[Platform]:
        """Converte dados de plataforma para objeto Platform."""
        if not platform_dict:
            return None
        
        return Platform(
            id=platform_dict['id'],
            name=platform_dict['name'],
            symbol=platform_dict['symbol'],
            slug=platform_dict['slug'],
            token_address=platform_dict['token_address']
        )
    
    def _parse_crypto_data(self, crypto_dict: Dict) -> CryptoData:
        """Converte dados da API para objeto CryptoData."""
        return CryptoData(
            id=crypto_dict['id'],
            name=crypto_dict['name'],
            symbol=crypto_dict['symbol'],
            slug=crypto_dict['slug'],
            cmc_rank=crypto_dict['cmc_rank'],
            circulating_supply=crypto_dict['circulating_supply'],
            total_supply=crypto_dict['total_supply'],
            max_supply=crypto_dict.get('max_supply'),
            infinite_supply=crypto_dict['infinite_supply'],
            quote_usd=self._parse_quote_data(crypto_dict['quote']['USD']),
            num_market_pairs=crypto_dict.get('num_market_pairs', 0),
            date_added=crypto_dict.get('date_added', ''),
            tags=crypto_dict.get('tags', []),
            platform=self._parse_platform(crypto_dict.get('platform')),
            minted_market_cap=crypto_dict.get('minted_market_cap'),
            last_updated=crypto_dict.get('last_updated', '')
        )
    
    def atualizar_cache(self, limit: int = 100) -> None:
        """Atualiza o cache com as top criptomoedas."""
        try:
            params = {
                'start': 1,
                'limit': limit,
                'convert': 'USD'
            }
            
            data = self._fazer_requisicao('/cryptocurrency/listings/latest', params)
            
            cryptos_dict = {}
            cryptos_list = []
            
            for crypto_raw in data['data']:
                crypto_obj = self._parse_crypto_data(crypto_raw)
                cryptos_dict[crypto_obj.symbol] = crypto_obj
                cryptos_list.append(crypto_obj)
            
            self.cache = CryptoCache(
                timestamp=datetime.now(),
                total_count=data['status']['total_count'],
                cryptos=cryptos_dict,
                cryptos_list=cryptos_list
            )
            
        except Exception as e:
            raise Exception(f"Erro ao atualizar cache: {str(e)}")
    
    def obter_preco_cripto(self, simbolo: str) -> Dict:
        """
        Obtém informações detalhadas de preço de uma criptomoeda.
        
        Args:
            simbolo: Símbolo da criptomoeda (ex: BTC, ETH)
            
        Returns:
            Dicionário com informações de preço ou erro
        """
        simbolo = simbolo.upper()
        
        # Atualiza cache se não existir ou estiver desatualizado (> 5 min)
        if not self.cache or (datetime.now() - self.cache.timestamp).seconds > 900:
            try:
                self.atualizar_cache()
            except Exception as e:
                return {"erro": f"Erro ao atualizar dados: {str(e)}"}
        
        # Busca no cache
        if simbolo not in self.cache.cryptos:
            return {"erro": f"Criptomoeda '{simbolo}' não encontrada no top 100"}
        
        crypto = self.cache.cryptos[simbolo]
        quote = crypto.quote_usd
        
        return {
            "simbolo": crypto.symbol,
            "nome": crypto.name,
            "rank": crypto.cmc_rank,
            "preco_usd": quote.price,
            "variacao_1h": quote.percent_change_1h,
            "variacao_24h": quote.percent_change_24h,
            "variacao_7d": quote.percent_change_7d,
            "variacao_30d": quote.percent_change_30d,
            "market_cap": quote.market_cap,
            "volume_24h": quote.volume_24h,
            "volume_change_24h": quote.volume_change_24h,
            "dominancia_mercado": quote.market_cap_dominance,
            "supply_circulante": crypto.circulating_supply,
            "supply_total": crypto.total_supply,
            "supply_max": crypto.max_supply
        }
