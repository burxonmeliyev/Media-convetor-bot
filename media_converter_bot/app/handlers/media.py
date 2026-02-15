import os
import logging
from pathlib import Path

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import MAX_FILE_SIZE_MB, DOWNLOADS_DIR
from app.database.database import Database
from app.database.models import User
from app.locales.texts import get_text
from app.keyboards.user_kb import (
    video_actions_keyboard,
    audio_actions_keyboard,
    image_actions_keyboard,
    back_to_menu_keyboard,
)
from app.services.converter import MediaConverter

logger = logging.getLogger(__name__)
router = Router()
converter = MediaConverter()


class ConvertState(StatesGroup):
    waiting_action = State()


MIME_VIDEO = {"video/mp4", "video/x-msvideo", "video/x-matroska", "video/quicktime", "video/webm"}
MIME_AUDIO = {"audio/mpeg", "audio/wav", "audio/aac", "audio/ogg", "audio/x-wav", "audio/mp4"}
MIME_IMAGE = {"image/jpeg", "image/png", "image/webp", "image/gif", "image/bmp"}


def _detect_type(message: Message) -> str | None:
    if message.video or message.video_note:
        return "video"
    if message.audio or message.voice:
        return "audio"
    if message.photo:
        return "image"
    if message.document and message.document.mime_type:
        mime = message.document.mime_type
        if mime in MIME_VIDEO:
            return "video"
        if mime in MIME_AUDIO:
            return "audio"
        if mime in MIME_IMAGE:
            return "image"
    return None


async def _download_file(bot: Bot, file_id: str, extension: str) -> str:
    file = await bot.get_file(file_id)
    filename = f"{file_id[:16]}.{extension}"
    dest = DOWNLOADS_DIR / filename
    await bot.download_file(file.file_path, dest)
    return str(dest)


def _get_file_id_and_ext(message: Message) -> tuple[str, str]:
    if message.video:
        ext = "mp4"
        return message.video.file_id, ext
    if message.video_note:
        return message.video_note.file_id, "mp4"
    if message.audio:
        name = message.audio.file_name or "audio.mp3"
        ext = Path(name).suffix.lstrip(".") or "mp3"
        return message.audio.file_id, ext
    if message.voice:
        return message.voice.file_id, "ogg"
    if message.photo:
        return message.photo[-1].file_id, "jpg"
    if message.document:
        name = message.document.file_name or "file"
        ext = Path(name).suffix.lstrip(".") or "bin"
        return message.document.file_id, ext
    return "", ""


def _get_file_size(message: Message) -> int:
    if message.video:
        return message.video.file_size or 0
    if message.video_note:
        return message.video_note.file_size or 0
    if message.audio:
        return message.audio.file_size or 0
    if message.voice:
        return message.voice.file_size or 0
    if message.photo:
        return message.photo[-1].file_size or 0
    if message.document:
        return message.document.file_size or 0
    return 0


# ─── Receive media ───────────────────────────────────────────
@router.message(F.video | F.video_note | F.audio | F.voice | F.photo | F.document)
async def receive_media(message: Message, state: FSMContext, db_user: User):
    lang = db_user.language if db_user else "uz"
    media_type = _detect_type(message)

    if not media_type:
        await message.answer(get_text("unsupported", lang))
        return

    file_size = _get_file_size(message)
    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        await message.answer(get_text("file_too_large", lang, max_size=MAX_FILE_SIZE_MB))
        return

    file_id, ext = _get_file_id_and_ext(message)
    await state.update_data(file_id=file_id, extension=ext, media_type=media_type, file_size=file_size)
    await state.set_state(ConvertState.waiting_action)

    keyboards = {
        "video": video_actions_keyboard,
        "audio": audio_actions_keyboard,
        "image": image_actions_keyboard,
    }
    text_keys = {
        "video": "choose_video_action",
        "audio": "choose_audio_action",
        "image": "choose_image_action",
    }

    kb_func = keyboards[media_type]
    await message.answer(
        get_text(text_keys[media_type], lang),
        reply_markup=kb_func(lang),
    )


# ─── Cancel ──────────────────────────────────────────────────
@router.callback_query(F.data == "cancel")
async def cancel_action(callback: CallbackQuery, state: FSMContext, db_user: User):
    lang = db_user.language if db_user else "uz"
    await state.clear()
    await callback.message.edit_text(
        get_text("cancelled", lang),
        reply_markup=back_to_menu_keyboard(lang),
    )
    await callback.answer()


# ─── Convert callback ───────────────────────────────────────
@router.callback_query(F.data.startswith("convert_"))
async def process_convert(callback: CallbackQuery, state: FSMContext, bot: Bot, db: Database, db_user: User):
    lang = db_user.language if db_user else "uz"
    data = await state.get_data()

    if not data.get("file_id"):
        await callback.answer(get_text("send_file", lang), show_alert=True)
        return

    target_format = callback.data.replace("convert_", "")
    await callback.message.edit_text(get_text("converting_to", lang, format=target_format.upper()))

    input_path = None
    output_path = None
    try:
        input_path = await _download_file(bot, data["file_id"], data["extension"])
        media_type = data["media_type"]

        if media_type == "video":
            success, result = await converter.convert_video(input_path, target_format)
        elif media_type == "audio":
            success, result = await converter.convert_audio(input_path, target_format)
        elif media_type == "image":
            success, result = await converter.convert_image(input_path, target_format)
        else:
            await callback.message.edit_text(get_text("unsupported", lang))
            return

        if not success:
            await callback.message.edit_text(get_text("error", lang, error=result[:200]))
            return

        output_path = result
        output_file = FSInputFile(output_path)
        await callback.message.edit_text(get_text("done", lang))

        if media_type == "video":
            await callback.message.answer_document(output_file)
        elif media_type == "audio":
            await callback.message.answer_document(output_file)
        elif media_type == "image":
            await callback.message.answer_document(output_file)

        await db.log_conversion(
            user_id=callback.from_user.id,
            source_format=data["extension"],
            target_format=target_format,
            file_size=data.get("file_size", 0),
            conversion_type=media_type,
        )
    except Exception as e:
        logger.error(f"Conversion error: {e}")
        await callback.message.edit_text(get_text("error", lang, error=str(e)[:200]))
    finally:
        converter.cleanup(input_path or "", output_path or "")
        await state.clear()
    await callback.answer()


# ─── Extract audio ───────────────────────────────────────────
@router.callback_query(F.data == "extract_audio")
async def process_extract_audio(callback: CallbackQuery, state: FSMContext, bot: Bot, db: Database, db_user: User):
    lang = db_user.language if db_user else "uz"
    data = await state.get_data()

    if not data.get("file_id"):
        await callback.answer(get_text("send_file", lang), show_alert=True)
        return

    await callback.message.edit_text(get_text("processing", lang))

    input_path = None
    output_path = None
    try:
        input_path = await _download_file(bot, data["file_id"], data["extension"])
        success, result = await converter.extract_audio(input_path, "mp3")

        if not success:
            await callback.message.edit_text(get_text("error", lang, error=result[:200]))
            return

        output_path = result
        output_file = FSInputFile(output_path)
        await callback.message.edit_text(get_text("done", lang))
        await callback.message.answer_document(output_file)

        await db.log_conversion(
            user_id=callback.from_user.id,
            source_format=data["extension"],
            target_format="mp3",
            file_size=data.get("file_size", 0),
            conversion_type="extract_audio",
        )
    except Exception as e:
        logger.error(f"Extract audio error: {e}")
        await callback.message.edit_text(get_text("error", lang, error=str(e)[:200]))
    finally:
        converter.cleanup(input_path or "", output_path or "")
        await state.clear()
    await callback.answer()


# ─── Compress ────────────────────────────────────────────────
@router.callback_query(F.data.startswith("compress_"))
async def process_compress(callback: CallbackQuery, state: FSMContext, bot: Bot, db: Database, db_user: User):
    lang = db_user.language if db_user else "uz"
    data = await state.get_data()

    if not data.get("file_id"):
        await callback.answer(get_text("send_file", lang), show_alert=True)
        return

    compress_type = callback.data.replace("compress_", "")
    await callback.message.edit_text(get_text("processing", lang))

    input_path = None
    output_path = None
    try:
        input_path = await _download_file(bot, data["file_id"], data["extension"])

        if compress_type == "video":
            success, result = await converter.compress_video(input_path)
        elif compress_type == "audio":
            success, result = await converter.compress_audio(input_path)
        elif compress_type == "image":
            success, result = await converter.compress_image(input_path)
        else:
            await callback.message.edit_text(get_text("unsupported", lang))
            return

        if not success:
            await callback.message.edit_text(get_text("error", lang, error=result[:200]))
            return

        output_path = result
        output_file = FSInputFile(output_path)
        await callback.message.edit_text(get_text("done", lang))
        await callback.message.answer_document(output_file)

        await db.log_conversion(
            user_id=callback.from_user.id,
            source_format=data["extension"],
            target_format=f"compressed_{compress_type}",
            file_size=data.get("file_size", 0),
            conversion_type=f"compress_{compress_type}",
        )
    except Exception as e:
        logger.error(f"Compress error: {e}")
        await callback.message.edit_text(get_text("error", lang, error=str(e)[:200]))
    finally:
        converter.cleanup(input_path or "", output_path or "")
        await state.clear()
    await callback.answer()
