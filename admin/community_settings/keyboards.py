from telegram import InlineKeyboardButton


def build_community_settings_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                text="إضافة مجتمع ➕",
                callback_data="add_community",
            ),
            InlineKeyboardButton(
                text="تحديث مجتمع ✏️",
                callback_data="update_community",
            ),
            InlineKeyboardButton(
                text="حذف مجتمع ❖",
                callback_data="remove_community",
            ),
        ],
    ]
    return keyboard


def build_update_community_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                "تحديث ID المجموعة",
                callback_data="update_group_id",
            ),
            InlineKeyboardButton(
                "تحديث الدولة",
                callback_data="update_country",
            ),
            InlineKeyboardButton(
                "تحديث اللغة",
                callback_data="update_lang",
            ),
        ],
        [
            InlineKeyboardButton(
                "تحديث المنصة",
                callback_data="update_community_platform",
            ),
        ],
    ]
    return keyboard
