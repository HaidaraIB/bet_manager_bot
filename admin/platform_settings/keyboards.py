from telegram import InlineKeyboardButton


def build_platform_settings_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                text="إضافة منصة ➕",
                callback_data="add_platform",
            ),
            InlineKeyboardButton(
                text="تحديث منصة ✏️",
                callback_data="update_platform",
            ),
            InlineKeyboardButton(
                text="حذف منصة ✖️",
                callback_data="remove_platform",
            ),
        ],
    ]
    return keyboard


def build_update_platform_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                "تحديث الاسم",
                callback_data="update_name",
            ),
        ],
    ]
    return keyboard
