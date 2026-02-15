from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from app.database.database import Database
from app.database.models import User
from app.locales.texts import get_text
from app.keyboards.user_kb import (
    main_menu_keyboard,
    back_to_menu_keyboard,
    language_keyboard,
)

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database, db_user: User):
    lang = db_user.language if db_user else "uz"
    name = message.from_user.full_name
    await message.answer(
        get_text("welcome", lang, name=name),
        reply_markup=main_menu_keyboard(lang),
    )


@router.message(Command("help"))
async def cmd_help(message: Message, db_user: User):
    lang = db_user.language if db_user else "uz"
    await message.answer(
        get_text("help", lang),
        reply_markup=back_to_menu_keyboard(lang),
    )


@router.message(Command("settings"))
async def cmd_settings(message: Message, db_user: User):
    lang = db_user.language if db_user else "uz"
    await message.answer(
        get_text("settings", lang),
        reply_markup=language_keyboard(),
    )


# ─── Main menu button handlers ──────────────────────────────
@router.callback_query(F.data == "menu_back")
async def menu_back(callback: CallbackQuery, db_user: User):
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_text("main_menu", lang),
        reply_markup=main_menu_keyboard(lang),
    )
    await callback.answer()


@router.callback_query(F.data == "menu_convert")
async def menu_convert(callback: CallbackQuery, db_user: User):
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_text("convert_prompt", lang),
        reply_markup=back_to_menu_keyboard(lang),
    )
    await callback.answer()


@router.callback_query(F.data == "menu_help")
async def menu_help(callback: CallbackQuery, db_user: User):
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_text("help", lang),
        reply_markup=back_to_menu_keyboard(lang),
    )
    await callback.answer()


@router.callback_query(F.data == "menu_settings")
async def menu_settings(callback: CallbackQuery, db_user: User):
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_text("settings", lang),
        reply_markup=language_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu_language")
async def menu_language(callback: CallbackQuery, db_user: User):
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_text("settings", lang),
        reply_markup=language_keyboard(),
    )
    await callback.answer()


@router.message(F.text)
async def handle_text(message: Message, db_user: User):
    lang = db_user.language if db_user else "uz"
    await message.answer(
        get_text("send_file", lang),
        reply_markup=main_menu_keyboard(lang),
    )
