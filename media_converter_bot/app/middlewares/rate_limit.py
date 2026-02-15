import time
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from config import RATE_LIMIT_SECONDS


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self):
        self._timestamps: Dict[int, float] = {}
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        now = time.time()
        last = self._timestamps.get(user_id, 0)

        if now - last < RATE_LIMIT_SECONDS:
            remaining = round(RATE_LIMIT_SECONDS - (now - last), 1)
            await event.answer(f"⏳ {remaining}s kuting...")
            return

        self._timestamps[user_id] = now
        return await handler(event, data)
