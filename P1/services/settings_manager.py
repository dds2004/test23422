# services/settings_manager.py
import yaml
import os
from typing import Dict, Any
from pathlib import Path

class SettingsManager:
    """Управление глобальными настройками приложения"""
    
    DEFAULT_SETTINGS = {
        'exchange': {
            'default': 'bybit',
            'supported': ['bybit', 'mexc']
        },
        'logging': {
            'level': 'INFO',
            'max_file_size_mb': 10,
            'backup_count': 5,
            'log_to_file': True,
            'log_path': 'data/logs/bot.log'
        },
        'gui': {
            'theme': 'dark',
            'update_interval_ms': 1000,
            'window_size': [1200, 800]
        },
        'cache': {
            'price_update_interval_sec': 5
        },
        'telegram': {
            'bot_token': '',
            'chat_id': ''
        }
    }

    def __init__(self, config_path: str = "config/app_config.yaml"):
        self.config_path = Path(config_path)
        self.settings = self.load()

    def load(self) -> Dict[str, Any]:
        """Загружает настройки из YAML, при отсутствии создаёт с дефолтными"""
        if not self.config_path.exists():
            self.save(self.DEFAULT_SETTINGS)
            return self.DEFAULT_SETTINGS.copy()
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            # рекурсивно дополняем недостающие ключи
            return self._merge_defaults(data)
        except Exception as e:
            print(f"Ошибка загрузки конфига: {e}, использую дефолт")
            return self.DEFAULT_SETTINGS.copy()

    def _merge_defaults(self, data: Dict) -> Dict:
        """Дополняет переданный словарь значениями по умолчанию"""
        result = {}
        for key, default_value in self.DEFAULT_SETTINGS.items():
            if key in data:
                if isinstance(default_value, dict) and isinstance(data[key], dict):
                    # рекурсивное слияние
                    result[key] = self._merge_defaults(data[key])
                else:
                    result[key] = data[key]
            else:
                result[key] = default_value
        return result

    def save(self, settings: Dict = None):
        """Сохраняет настройки в YAML"""
        if settings is None:
            settings = self.settings
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(settings, f, allow_unicode=True, indent=2, default_flow_style=False)
        self.settings = settings

    def get(self, key_path: str, default=None):
        """Получает значение по точечному пути (например, 'logging.level')"""
        keys = key_path.split('.')
        value = self.settings
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key_path: str, value):
        """Устанавливает значение по точечному пути"""
        keys = key_path.split('.')
        target = self.settings
        for k in keys[:-1]:
            target = target.setdefault(k, {})
        target[keys[-1]] = value
        self.save()