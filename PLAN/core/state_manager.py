# core/state_manager.py

import json
import os
from typing import Dict, Any, Optional
from datetime import datetime
from loguru import logger

class StateManager:
    """Управление состоянием бота (сохранение/загрузка)"""
    
    def __init__(self, state_file: str = "data/bot_state.json"):
        self.state_file = state_file
        self.state = self.load()
    
    def load(self) -> Dict:
        """Загружает состояние из файла"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Ошибка загрузки состояния: {e}")
        return {}
    
    def save(self):
        """Сохраняет состояние в файл"""
        try:
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(self.state, f, indent=2, default=str)
            logger.info("Состояние сохранено")
        except Exception as e:
            logger.error(f"Ошибка сохранения состояния: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Получает значение по ключу"""
        return self.state.get(key, default)
    
    def set(self, key: str, value: Any):
        """Устанавливает значение"""
        self.state[key] = value
        self.save()
    
    def update(self, data: Dict):
        """Обновляет состояние"""
        self.state.update(data)
        self.save()