from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject
from app.database.database import Database


class AuthMiddleware(BaseMiddleware):
    def __init__(self, db: Database):
        self.db = db
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = None
        if isinstance(event, Message) and event.from_user:
            user = event.from_user
        elif isinstance(event, CallbackQuery) and event.from_user:
            user = event.from_user

        if user:
            await self.db.add_user(
                user_id=user.id,
                username=user.username,
                full_name=user.full_name,
            )
            await self.db.update_last_active(user.id)

            db_user = await self.db.get_user(user.id)
            if db_user and db_user.is_blocked:
                from app.locales.texts import get_text

                lang = db_user.language if db_user else "uz"
                if isinstance(event, Message):
                    await event.answer(get_text("blocked", lang))
                elif isinstance(event, CallbackQuery):
                    await event.answer(get_text("blocked", lang), show_alert=True)
                return

            data["db"] = self.db
            data["db_user"] = db_user

        return await handler(event, data)
