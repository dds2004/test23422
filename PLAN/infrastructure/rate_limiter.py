# infrastructure/rate_limiter.py

import time
from collections import deque
from threading import Lock

class RateLimiter:
    """Ограничитель частоты запросов"""
    
    def __init__(self, max_requests: int = 10, time_window: int = 1):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = deque()
        self.lock = Lock()
    
    def wait(self):
        """Ожидает, пока не станет доступно место для запроса"""
        with self.lock:
            now = time.time()
            # Удаляем старые запросы
            while self.requests and now - self.requests[0] > self.time_window:
                self.requests.popleft()
            
            if len(self.requests) >= self.max_requests:
                sleep_time = self.time_window - (now - self.requests[0])
                if sleep_time > 0:
                    time.sleep(sleep_time)
                    self.requests.popleft()
            
            self.requests.append(time.time())