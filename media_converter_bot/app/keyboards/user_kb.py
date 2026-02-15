from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from app.locales.texts import get_text


def language_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🇺🇿 O'zbek", callback_data="lang_uz"),
        InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"),
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
    )
    return builder.as_markup()


def main_menu_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=get_text("btn_convert", lang), callback_data="menu_convert"),
    )
    builder.row(
        InlineKeyboardButton(text=get_text("btn_help", lang), callback_data="menu_help"),
        InlineKeyboardButton(text=get_text("btn_settings", lang), callback_data="menu_settings"),
    )
    builder.row(
        InlineKeyboardButton(text=get_text("btn_language", lang), callback_data="menu_language"),
    )
    return builder.as_markup()


def back_to_menu_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=get_text("back", lang), callback_data="menu_back"),
    )
    return builder.as_markup()


def video_actions_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📹 MP4", callback_data="convert_mp4"),
        InlineKeyboardButton(text="📹 AVI", callback_data="convert_avi"),
    )
    builder.row(
        InlineKeyboardButton(text="📹 MKV", callback_data="convert_mkv"),
        InlineKeyboardButton(text="📹 MOV", callback_data="convert_mov"),
    )
    builder.row(
        InlineKeyboardButton(
            text=get_text("extract_audio", lang), callback_data="extract_audio"
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text=get_text("compress", lang), callback_data="compress_video"
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text=get_text("cancel", lang), callback_data="cancel"
        ),
    )
    return builder.as_markup()


def audio_actions_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🎵 MP3", callback_data="convert_mp3"),
        InlineKeyboardButton(text="🎵 WAV", callback_data="convert_wav"),
    )
    builder.row(
        InlineKeyboardButton(text="🎵 AAC", callback_data="convert_aac"),
        InlineKeyboardButton(text="🎵 OGG", callback_data="convert_ogg"),
    )
    builder.row(
        InlineKeyboardButton(
            text=get_text("compress", lang), callback_data="compress_audio"
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text=get_text("cancel", lang), callback_data="cancel"
        ),
    )
    return builder.as_markup()


def image_actions_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🖼 JPG", callback_data="convert_jpg"),
        InlineKeyboardButton(text="🖼 PNG", callback_data="convert_png"),
    )
    builder.row(
        InlineKeyboardButton(text="🖼 WEBP", callback_data="convert_webp"),
    )
    builder.row(
        InlineKeyboardButton(
            text=get_text("compress", lang), callback_data="compress_image"
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text=get_text("cancel", lang), callback_data="cancel"
        ),
    )
    return builder.as_markup()
