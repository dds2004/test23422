# infrastructure/exchange_client.py
import ccxt

class ExchangeClient:
    def __init__(self, exchange_id: str, api_key: str, api_secret: str, testnet: bool = True):
        self.exchange_id = exchange_id
        self.exchange = getattr(ccxt, exchange_id)({
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True,
            'options': {'defaultType': 'spot'}
        })
        if testnet:
            self.exchange.set_sandbox_mode(True)