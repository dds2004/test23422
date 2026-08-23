# services/notification_service.py

import requests
from loguru import logger
import socket

class NotificationService:
    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.enabled = bool(bot_token and chat_id)

    def _internet_available(self):
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except OSError:
            return False

    def send_message(self, text: str) -> bool:
        if not self.enabled:
            logger.debug("Уведомления отключены")
            return False

        if not self._internet_available():
            logger.error("Нет интернет-соединения")
            return False

        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            payload = {'chat_id': self.chat_id, 'text': text, 'parse_mode': 'HTML'}
            response = requests.post(url, json=payload, timeout=15)  # увеличили таймаут до 15 сек
            if response.status_code == 200:
                logger.info("Уведомление отправлено в Telegram")
                return True
            else:
                logger.error(f"Ошибка отправки: код {response.status_code}, ответ: {response.text}")
                return False
        except requests.exceptions.Timeout:
            logger.error("Таймаут при подключении к Telegram API (проверьте интернет и доступность api.telegram.org)")
            return False
        except requests.exceptions.ConnectionError:
            logger.error("Ошибка подключения к Telegram API (возможно, блокировка)")
            return False
        except Exception as e:
            logger.error(f"Ошибка отправки уведомления: {e}")
            return False