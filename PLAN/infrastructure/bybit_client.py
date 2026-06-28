# infrastructure/bybit_client.py

import ccxt
import time
import os
from typing import Dict, List, Optional, Any
from loguru import logger
from dotenv import load_dotenv

# Загружаем переменные из .env
load_dotenv()

class BybitClient:
    """Клиент для работы с Bybit API"""
    
    def __init__(self, api_key: str = None, api_secret: str = None, testnet: bool = None):
        # Если ключи не переданы, берём из окружения
        if api_key is None:
            api_key = os.getenv('BYBIT_API_KEY')
        if api_secret is None:
            api_secret = os.getenv('BYBIT_API_SECRET')
        if testnet is None:
            testnet_str = os.getenv('BYBIT_TESTNET', 'True').lower()
            testnet = testnet_str in ('true', '1', 'yes')
        
        self.exchange = ccxt.bybit({
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True,
            'options': {
                'defaultType': 'spot',
            }
        })
        
        if testnet:
            self.exchange.set_sandbox_mode(True)
        
        self.testnet = testnet
        logger.info(f"BybitClient инициализирован (testnet={testnet})")