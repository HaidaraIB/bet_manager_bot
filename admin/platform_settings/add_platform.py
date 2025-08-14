from telegram import (
    Chat,
    Update,
    ReplyKeyboardRemove,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from common.keyboards import (
    build_admin_keyboard,
    build_back_button,
    build_back_to_home_page_button,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from admin.platform_settings.platform_settings import platform_settings_handler
from start import admin_command
import models
from custom_filters import Admin
from common.constants import HOME_PAGE_TEXT

NAME= range(1)


async def add_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await update.callback_query.edit_message_text(
            text="أدخل اسم المنصة الجديدة:",
            reply_markup=InlineKeyboardMarkup(
                [
                    build_back_button("back_to_platform_settings"),
                    build_back_to_home_page_button()[0],
                ]
            ),
        )
        return NAME


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        name = update.message.text
        with models.session_scope() as s:
            platform = s.get(models.Platform, name)
            if platform:
                await update.message.reply_text(text="هذه المنصة موجودة بالفعل ❗️")
                return
            platform = models.Platform(name=update.message.text)
            s.add(platform)
        await update.message.reply_text(
            text="تمت إضافة المنصة بنجاح ✅",
            reply_markup=ReplyKeyboardRemove(),
        )
        await update.message.reply_text(
            text=HOME_PAGE_TEXT,
            reply_markup=build_admin_keyboard(),
        )
        return ConversationHandler.END


add_platform_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            add_platform,
            "^add_platform$",
        )
    ],
    states={
        NAME: [
            MessageHandler(
                filters=filters.TEXT & ~filters.COMMAND,
                callback=get_name,
            )
        ],
    },
    fallbacks=[
        platform_settings_handler,
        admin_command,
        back_to_admin_home_page_handler,
    ],
)
