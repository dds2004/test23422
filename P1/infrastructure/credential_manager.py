# infrastructure/credential_manager.py
import os
import json
from cryptography.fernet import Fernet
from typing import Dict, Optional
from pathlib import Path

class CredentialManager:
    """Менеджер для безопасного хранения API-ключей"""
    
    def __init__(self, storage_dir: str = "data"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        self.key_file = self.storage_dir / "secret.key"
        self.cred_file = self.storage_dir / "credentials.enc"
        self._fernet = None
        self._load_or_create_key()

    def _load_or_create_key(self):
        """Загружает или создаёт ключ шифрования"""
        if self.key_file.exists():
            with open(self.key_file, 'rb') as f:
                key = f.read()
        else:
            key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(key)
        self._fernet = Fernet(key)

    def save_credentials(self, credentials: Dict[str, Dict[str, str]]):
        """
        Сохраняет учётные данные.
        Формат: {'bybit': {'api_key': '...', 'api_secret': '...'}, 'mexc': {...}}
        """
        json_str = json.dumps(credentials, indent=2)
        encrypted = self._fernet.encrypt(json_str.encode())
        with open(self.cred_file, 'wb') as f:
            f.write(encrypted)

    def load_credentials(self) -> Dict[str, Dict[str, str]]:
        """Загружает учётные данные, возвращает словарь"""
        if not self.cred_file.exists():
            return {}
        try:
            with open(self.cred_file, 'rb') as f:
                encrypted = f.read()
            decrypted = self._fernet.decrypt(encrypted)
            return json.loads(decrypted.decode())
        except Exception as e:
            print(f"Ошибка загрузки учётных данных: {e}")
            return {}

    def get_api_keys(self, exchange: str) -> Optional[Dict[str, str]]:
        """Получает ключи для конкретной биржи"""
        creds = self.load_credentials()
        return creds.get(exchange.lower())

    def set_api_keys(self, exchange: str, api_key: str, api_secret: str):
        """Устанавливает ключи для биржи"""
        creds = self.load_credentials()
        creds[exchange.lower()] = {'api_key': api_key, 'api_secret': api_secret}
        self.save_credentials(creds)