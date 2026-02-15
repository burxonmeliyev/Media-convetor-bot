import logging

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import ADMIN_PASSWORD
from app.database.database import Database
from app.database.models import User
from app.locales.texts import get_admin_text, get_text
from app.keyboards.admin_kb import (
    admin_main_keyboard,
    admin_users_keyboard,
    admin_user_actions_keyboard,
    admin_broadcast_keyboard,
    admin_monitoring_keyboard,
    cancel_keyboard,
)
from app.utils.helpers import is_admin, get_system_stats, get_error_logs
from app.services.broadcast import BroadcastService

logger = logging.getLogger(__name__)
router = Router()


class AdminState(StatesGroup):
    waiting_password = State()
    waiting_user_search = State()
    waiting_broadcast_all = State()
    waiting_broadcast_premium = State()


def _admin_check(user_id: int) -> bool:
    return is_admin(user_id)


# ─── /admin command ──────────────────────────────────────────
@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext, db_user: User):
    if not _admin_check(message.from_user.id):
        lang = db_user.language if db_user else "uz"
        await message.answer(get_text("admin_only", lang))
        return
    lang = db_user.language if db_user else "uz"
    await message.answer(get_admin_text("enter_password", lang))
    await state.set_state(AdminState.waiting_password)


@router.message(AdminState.waiting_password)
async def check_admin_password(message: Message, state: FSMContext, db_user: User):
    if not _admin_check(message.from_user.id):
        return
    lang = db_user.language if db_user else "uz"
    await message.delete()
    if message.text and message.text.strip() == ADMIN_PASSWORD:
        await state.clear()
        await message.answer(
            get_admin_text("panel", lang),
            reply_markup=admin_main_keyboard(),
        )
    else:
        await state.clear()
        await message.answer(get_admin_text("wrong_password", lang))


# ─── Back to admin panel ─────────────────────────────────────
@router.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery, state: FSMContext, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    await state.clear()
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_admin_text("panel", lang),
        reply_markup=admin_main_keyboard(),
    )
    await callback.answer()


# ═══════════════════════════════════════════════════════════
# USERS MANAGEMENT
# ═══════════════════════════════════════════════════════════
@router.callback_query(F.data == "admin_users")
async def admin_users_menu(callback: CallbackQuery, db: Database, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"

    total = await db.get_total_users_count()
    active = total - await db.get_blocked_users_count()
    blocked = await db.get_blocked_users_count()
    premium = await db.get_premium_users_count()

    await callback.message.edit_text(
        get_admin_text("users_list", lang, total=total, active=active, blocked=blocked, premium=premium),
        reply_markup=admin_users_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin_users_list")
async def admin_users_list(callback: CallbackQuery, db: Database, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return

    users = await db.get_all_users()
    if not users:
        await callback.answer("Foydalanuvchilar yo'q", show_alert=True)
        return

    text = "👤 <b>Foydalanuvchilar ro'yxati</b>\n\n"
    for i, u in enumerate(users[:20], 1):
        status = "🔴" if u.is_blocked else "🟢"
        premium = "⭐" if u.is_premium else ""
        name = u.full_name or "Noma'lum"
        text += f"{i}. {status}{premium} <code>{u.user_id}</code> — {name}\n"

    if len(users) > 20:
        text += f"\n... va yana {len(users) - 20} ta"

    await callback.message.edit_text(text, reply_markup=admin_users_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin_user_search")
async def admin_user_search_prompt(callback: CallbackQuery, state: FSMContext, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(get_admin_text("enter_user_id", lang))
    await state.set_state(AdminState.waiting_user_search)
    await callback.answer()


@router.message(AdminState.waiting_user_search)
async def admin_user_search_result(message: Message, state: FSMContext, db: Database, db_user: User):
    if not _admin_check(message.from_user.id):
        return
    lang = db_user.language if db_user else "uz"

    results = await db.search_user(message.text.strip())
    if not results:
        await message.answer(
            get_admin_text("user_not_found", lang),
            reply_markup=admin_users_keyboard(),
        )
        await state.clear()
        return

    user = results[0]
    conversions = await db.get_user_conversions_count(user.user_id)
    blocked_str = "✅ Ha" if user.is_blocked else "❌ Yo'q"
    premium_str = "✅ Ha" if user.is_premium else "❌ Yo'q"

    await message.answer(
        get_admin_text(
            "user_info", lang,
            user_id=user.user_id,
            full_name=user.full_name or "—",
            username=user.username or "—",
            language=user.language,
            is_blocked=blocked_str,
            is_premium=premium_str,
            created_at=user.created_at[:10] if user.created_at else "—",
            last_active=user.last_active[:10] if user.last_active else "—",
            conversions=conversions,
        ),
        reply_markup=admin_user_actions_keyboard(user.user_id, user.is_blocked, user.is_premium),
    )
    await state.clear()


# ─── Block / Unblock ─────────────────────────────────────────
@router.callback_query(F.data.startswith("admin_block_"))
async def admin_block_user(callback: CallbackQuery, db: Database, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    user_id = int(callback.data.split("_")[2])
    await db.set_blocked(user_id, True)
    await callback.message.edit_text(get_admin_text("user_blocked", lang), reply_markup=admin_users_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("admin_unblock_"))
async def admin_unblock_user(callback: CallbackQuery, db: Database, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    user_id = int(callback.data.split("_")[2])
    await db.set_blocked(user_id, False)
    await callback.message.edit_text(get_admin_text("user_unblocked", lang), reply_markup=admin_users_keyboard())
    await callback.answer()


# ─── Premium ─────────────────────────────────────────────────
@router.callback_query(F.data.startswith("admin_premium_"))
async def admin_grant_premium(callback: CallbackQuery, db: Database, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    user_id = int(callback.data.split("_")[2])
    await db.set_premium(user_id, True)
    await callback.message.edit_text(get_admin_text("user_premium_on", lang), reply_markup=admin_users_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("admin_unpremium_"))
async def admin_revoke_premium(callback: CallbackQuery, db: Database, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    user_id = int(callback.data.split("_")[2])
    await db.set_premium(user_id, False)
    await callback.message.edit_text(get_admin_text("user_premium_off", lang), reply_markup=admin_users_keyboard())
    await callback.answer()


# ═══════════════════════════════════════════════════════════
# STATISTICS
# ═══════════════════════════════════════════════════════════
@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery, db: Database, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"

    total_users = await db.get_total_users_count()
    today_users = await db.get_today_users_count()
    blocked_users = await db.get_blocked_users_count()
    premium_users = await db.get_premium_users_count()
    total_conversions = await db.get_total_conversions()
    today_conversions = await db.get_today_conversions()
    popular = await db.get_popular_formats(5)
    type_stats = await db.get_conversion_stats_by_type()

    popular_text = "\n".join(
        [f"  • {fmt.upper()}: {cnt}" for fmt, cnt in popular]
    ) or "  — ma'lumot yo'q"

    type_text = "\n".join(
        [f"  • {t}: {c}" for t, c in type_stats.items()]
    ) or "  — ma'lumot yo'q"

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    back_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_back")]
    ])

    await callback.message.edit_text(
        get_admin_text(
            "stats", lang,
            total_users=total_users,
            today_users=today_users,
            blocked_users=blocked_users,
            premium_users=premium_users,
            total_conversions=total_conversions,
            today_conversions=today_conversions,
            popular_formats=popular_text,
            type_stats=type_text,
        ),
        reply_markup=back_kb,
    )
    await callback.answer()


# ═══════════════════════════════════════════════════════════
# BROADCAST
# ═══════════════════════════════════════════════════════════
@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_menu(callback: CallbackQuery, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_admin_text("broadcast_menu", lang),
        reply_markup=admin_broadcast_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin_broadcast_all")
async def admin_broadcast_all_prompt(callback: CallbackQuery, state: FSMContext, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_admin_text("broadcast_prompt", lang),
        reply_markup=cancel_keyboard(),
    )
    await state.set_state(AdminState.waiting_broadcast_all)
    await callback.answer()


@router.callback_query(F.data == "admin_broadcast_premium")
async def admin_broadcast_premium_prompt(callback: CallbackQuery, state: FSMContext, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    await callback.message.edit_text(
        get_admin_text("broadcast_premium_prompt", lang),
        reply_markup=cancel_keyboard(),
    )
    await state.set_state(AdminState.waiting_broadcast_premium)
    await callback.answer()


@router.callback_query(F.data == "admin_cancel_broadcast")
async def admin_cancel_broadcast(callback: CallbackQuery, state: FSMContext, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    await state.clear()
    await callback.message.edit_text(
        get_admin_text("broadcast_cancelled", lang),
        reply_markup=admin_main_keyboard(),
    )
    await callback.answer()


@router.message(AdminState.waiting_broadcast_all)
async def admin_send_broadcast_all(message: Message, state: FSMContext, bot: Bot, db: Database, db_user: User):
    if not _admin_check(message.from_user.id):
        return
    lang = db_user.language if db_user else "uz"
    total = await db.get_total_users_count()
    await message.answer(get_admin_text("broadcast_started", lang, total=total))

    service = BroadcastService(bot, db)
    success, failed = await service.broadcast_all(message.text)

    await message.answer(
        get_admin_text("broadcast_done", lang, success=success, failed=failed),
        reply_markup=admin_main_keyboard(),
    )
    await state.clear()


@router.message(AdminState.waiting_broadcast_premium)
async def admin_send_broadcast_premium(message: Message, state: FSMContext, bot: Bot, db: Database, db_user: User):
    if not _admin_check(message.from_user.id):
        return
    lang = db_user.language if db_user else "uz"
    premium_count = await db.get_premium_users_count()
    await message.answer(get_admin_text("broadcast_started", lang, total=premium_count))

    service = BroadcastService(bot, db)
    success, failed = await service.broadcast_premium(message.text)

    await message.answer(
        get_admin_text("broadcast_done", lang, success=success, failed=failed),
        reply_markup=admin_main_keyboard(),
    )
    await state.clear()


# ═══════════════════════════════════════════════════════════
# MONITORING
# ═══════════════════════════════════════════════════════════
@router.callback_query(F.data == "admin_monitoring")
async def admin_monitoring(callback: CallbackQuery, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    stats = get_system_stats()
    await callback.message.edit_text(
        get_admin_text("monitoring", lang, **stats),
        reply_markup=admin_monitoring_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin_error_logs")
async def admin_error_logs(callback: CallbackQuery, db_user: User):
    if not _admin_check(callback.from_user.id):
        await callback.answer("🚫", show_alert=True)
        return
    lang = db_user.language if db_user else "uz"
    logs = get_error_logs()
    if logs:
        text = get_admin_text("error_logs", lang, logs=logs[:3500])
    else:
        text = get_admin_text("no_errors", lang)
    await callback.message.edit_text(text, reply_markup=admin_monitoring_keyboard())
    await callback.answer()
