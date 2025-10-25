"""
Middleware for rate limiting and security
"""

from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message
from datetime import datetime, timedelta
from collections import defaultdict

from src.config import settings


class ThrottlingMiddleware(BaseMiddleware):
    """Rate limiting middleware"""
    
    def __init__(self):
        self.user_timestamps: Dict[int, list] = defaultdict(list)
    
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id
        now = datetime.now()
        
        # Clean old timestamps
        cutoff = now - timedelta(seconds=settings.RATE_LIMIT_SECONDS)
        self.user_timestamps[user_id] = [
            ts for ts in self.user_timestamps[user_id] if ts > cutoff
        ]
        
        # Check rate limit
        if len(self.user_timestamps[user_id]) >= settings.RATE_LIMIT_MESSAGES:
            await event.answer(
                "⚠️ Слишком много запросов. Подождите немного."
            )
            return
        
        # Add current timestamp
        self.user_timestamps[user_id].append(now)
        
        # Continue processing
        return await handler(event, data)
