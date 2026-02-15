import asyncio
import logging
from aiogram import Bot
from app.database.database import Database

logger = logging.getLogger(__name__)


class BroadcastService:
    def __init__(self, bot: Bot, db: Database):
        self.bot = bot
        self.db = db

    async def broadcast_all(self, text: str, reply_markup=None) -> tuple[int, int]:
        users = await self.db.get_active_users()
        return await self._send_to_users(users, text, reply_markup)

    async def broadcast_premium(self, text: str, reply_markup=None) -> tuple[int, int]:
        users = await self.db.get_premium_users()
        return await self._send_to_users(users, text, reply_markup)

    async def _send_to_users(self, users, text: str, reply_markup=None) -> tuple[int, int]:
        success = 0
        failed = 0
        for user in users:
            try:
                await self.bot.send_message(
                    chat_id=user.user_id, text=text, reply_markup=reply_markup
                )
                success += 1
                await asyncio.sleep(0.05)
            except Exception as e:
                logger.warning(f"Broadcast failed for {user.user_id}: {e}")
                failed += 1
        return success, failed
