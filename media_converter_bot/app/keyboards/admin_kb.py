from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_main_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="👤 Foydalanuvchilar", callback_data="admin_users"),
        InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats"),
    )
    builder.row(
        InlineKeyboardButton(text="📢 Broadcast", callback_data="admin_broadcast"),
        InlineKeyboardButton(text="🖥 Monitoring", callback_data="admin_monitoring"),
    )
    return builder.as_markup()


def admin_users_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📋 Ro'yxat", callback_data="admin_users_list"),
        InlineKeyboardButton(text="🔍 Qidirish", callback_data="admin_user_search"),
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_back"),
    )
    return builder.as_markup()


def admin_user_actions_keyboard(user_id: int, is_blocked: bool, is_premium: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if is_blocked:
        builder.row(
            InlineKeyboardButton(
                text="🟢 Unblock", callback_data=f"admin_unblock_{user_id}"
            ),
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="🔴 Block", callback_data=f"admin_block_{user_id}"
            ),
        )
    if is_premium:
        builder.row(
            InlineKeyboardButton(
                text="❌ Premium olib tashlash",
                callback_data=f"admin_unpremium_{user_id}",
            ),
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="⭐ Premium berish",
                callback_data=f"admin_premium_{user_id}",
            ),
        )
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_users"),
    )
    return builder.as_markup()


def admin_broadcast_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="📢 Barchaga yuborish", callback_data="admin_broadcast_all"
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text="⭐ Premium foydalanuvchilarga",
            callback_data="admin_broadcast_premium",
        ),
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_back"),
    )
    return builder.as_markup()


def admin_monitoring_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔄 Yangilash", callback_data="admin_monitoring"),
        InlineKeyboardButton(text="📋 Xatolik loglar", callback_data="admin_error_logs"),
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_back"),
    )
    return builder.as_markup()


def cancel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin_cancel_broadcast"),
    )
    return builder.as_markup()
