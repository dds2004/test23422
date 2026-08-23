# core/event_bus.py

from typing import Dict, List, Callable, Any
from collections import defaultdict

class EventBus:
    """Простая шина событий для общения между модулями"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._subscribers = defaultdict(list)
        return cls._instance
    
    def subscribe(self, event_type: str, callback: Callable):
        """Подписывается на событие"""
        self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: str, callback: Callable):
        """Отписывается от события"""
        if event_type in self._subscribers:
            self._subscribers[event_type].remove(callback)
    
    def emit(self, event_type: str, data: Any = None):
        """Отправляет событие"""
        if event_type in self._subscribers:
            for callback in self._subscribers[event_type]:
                try:
                    callback(data)
                except Exception as e:
                    print(f"Ошибка в обработчике события {event_type}: {e}")