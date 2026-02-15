from aiogram import Router, F
from aiogram.types import CallbackQuery
from app.database.database import Database
from app.database.models import User
from app.locales.texts import get_text
from app.keyboards.user_kb import main_menu_keyboard

router = Router()


@router.callback_query(F.data.startswith("lang_"))
async def change_language(callback: CallbackQuery, db: Database, db_user: User):
    lang = callback.data.split("_")[1]
    await db.set_language(callback.from_user.id, lang)
    await callback.message.edit_text(
        get_text("lang_changed", lang) + "\n\n" + get_text("main_menu", lang),
        reply_markup=main_menu_keyboard(lang),
    )
    await callback.answer()
