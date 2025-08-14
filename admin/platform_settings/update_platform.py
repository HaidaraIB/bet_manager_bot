from telegram import (
    Update,
    Chat,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardRemove,
)
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)
from common.keyboards import build_back_button, build_back_to_home_page_button
from common.back_to_home_page import back_to_admin_home_page_handler
from admin.platform_settings.platform_settings import platform_settings_handler
from admin.platform_settings.keyboards import build_update_platform_keyboard
from custom_filters import Admin
from start import admin_command
import models

PLATFORM, SHOW_DETAILS, UPDATE_NAME = range(3)


# Step 1: Select platform
async def update_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            platforms = s.query(models.Platform).all()
            if not platforms:
                await update.callback_query.answer(
                    "لا توجد منصات لتحديثها.", show_alert=True
                )
                return ConversationHandler.END
            buttons = [
                [InlineKeyboardButton(p.name, callback_data=f"platform_{p.id}")]
                for p in platforms
            ]
        buttons.append(build_back_button("back_to_platform_settings"))
        buttons.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="اختر المنصة:",
            reply_markup=InlineKeyboardMarkup(buttons),
        )
        return PLATFORM


# Step 2: Show details and update buttons
async def choose_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.callback_query and update.callback_query.data.startswith("platform"):
            platform_id = int(update.callback_query.data.split("_")[1])
            context.user_data["platform_id"] = platform_id
        else:
            platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            context.user_data["platform_name"] = platform.name
            keyboard = [
                *build_update_platform_keyboard(),
                build_back_button("back_to_select_platform"),
                build_back_to_home_page_button()[0],
            ]
            if update.callback_query:
                await update.callback_query.edit_message_text(
                    text=str(platform),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            else:
                await update.message.reply_text(
                    text=str(platform),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            return SHOW_DETAILS


# Step 3: Update name
async def ask_update_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await update.callback_query.edit_message_text(
            text="أدخل الاسم الجديد:",
            reply_markup=InlineKeyboardMarkup(
                [
                    build_back_button("back_to_details"),
                    build_back_to_home_page_button()[0],
                ]
            ),
        )
        return UPDATE_NAME


async def save_update_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_name = update.message.text.strip()
        with models.session_scope() as s:
            platform = s.get(models.Platform, context.user_data["platform_id"])
            platform.name = new_name
        context.user_data["platform_name"] = new_name
        await update.message.reply_text(
            text="تم تحديث الاسم بنجاح ✅",
            reply_markup=ReplyKeyboardRemove(),
        )
    # Show details again
    return await choose_platform(update, context)


back_to_details = choose_platform

update_platform_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            update_platform,
            "^update_platform$",
        )
    ],
    states={
        PLATFORM: [
            CallbackQueryHandler(
                choose_platform,
                r"^platform_[0-9]+$",
            )
        ],
        SHOW_DETAILS: [
            CallbackQueryHandler(
                ask_update_name,
                "^update_name$",
            ),
        ],
        UPDATE_NAME: [
            MessageHandler(
                filters=filters.TEXT & ~filters.COMMAND,
                callback=save_update_name,
            ),
        ],
    },
    fallbacks=[
        platform_settings_handler,
        back_to_admin_home_page_handler,
        admin_command,
        CallbackQueryHandler(back_to_details, "^back_to_details$"),
    ],
)
