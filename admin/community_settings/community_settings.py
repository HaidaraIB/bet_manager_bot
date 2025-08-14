from telegram import Chat, Update, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, ConversationHandler
from common.keyboards import build_back_to_home_page_button
from admin.community_settings.keyboards import build_community_settings_keyboard
from custom_filters import Admin


async def community_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = build_community_settings_keyboard()
        keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="إعدادات المجتمعات 🪄",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return ConversationHandler.END


community_settings_handler = CallbackQueryHandler(
    community_settings,
    "^community_settings$|^back_to_community_settings$",
) 