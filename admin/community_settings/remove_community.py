from telegram import Chat, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, ConversationHandler
from admin.community_settings.community_settings import community_settings_handler
from admin.community_settings.keyboards import build_community_settings_keyboard
from start import admin_command
import models
from common.keyboards import build_back_button, build_back_to_home_page_button
from common.back_to_home_page import back_to_admin_home_page_handler
from custom_filters import Admin

PLATFORM, COMMUNITY = range(2)


async def remove_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            platforms = s.query(models.Platform).all()
            if not platforms:
                await update.callback_query.answer(
                    text="لا توجد منصات بعد.",
                    show_alert=True,
                )
                return ConversationHandler.END
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=p.name,
                            callback_data=f"platform_{p.id}",
                        )
                    ]
                    for p in platforms
                ],
                build_back_button("back_to_community_settings"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر المنصة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return PLATFORM


async def choose_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            platform_id = int(update.callback_query.data.replace("platform_", ""))
            context.user_data["platform_id"] = platform_id
            communities = (
                s.query(models.Community).filter_by(platform_id=platform_id).all()
            )
            if not communities:
                await update.callback_query.answer(
                    text="لا توجد مجتمعات لإزالتها.",
                    show_alert=True,
                )
                return ConversationHandler.END
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=f"{c.id} ({c.country.value})",
                            callback_data=f"community_{c.id}",
                        ),
                    ]
                    for c in communities
                ],
                build_back_button("back_to_choose_platform"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر من القائمة أدناه المجتمع الذي تريد إزالته.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return COMMUNITY


back_to_choose_platform = remove_community


async def choose_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            community_id = int(update.callback_query.data.split("_")[-1])
            community = s.get(models.Community, community_id)
            if community:
                s.delete(community)
                s.commit()
                await update.callback_query.answer(
                    text="تمت إزالة المجتمع بنجاح ✅",
                    show_alert=True,
                )
            communities = (
                s.query(models.Community)
                .filter_by(platform_id=context.user_data["platform_id"])
                .all()
            )
            if not communities:
                platforms = s.query(models.Platform).all()
                keyboard = [
                    *[
                        [
                            InlineKeyboardButton(
                                text=p.name,
                                callback_data=f"platform_{p.id}",
                            )
                        ]
                        for p in platforms
                    ],
                    build_back_button("back_to_community_settings"),
                    build_back_to_home_page_button()[0],
                ]
                await update.callback_query.edit_message_text(
                    text="اختر المنصة:",
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
                return PLATFORM
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=f"{c.id} ({c.country.value})",
                            callback_data=f"community_{c.id}",
                        ),
                    ]
                    for c in communities
                ],
                build_back_button("back_to_choose_platform"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر من القائمة أدناه المجتمع الذي تريد إزالته.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return COMMUNITY


remove_community_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            callback=remove_community,
            pattern=r"^remove_community$",
        ),
    ],
    states={
        PLATFORM: [
            CallbackQueryHandler(
                choose_platform,
                r"^platform_",
            ),
        ],
        COMMUNITY: [
            CallbackQueryHandler(
                choose_community,
                r"^community_",
            ),
        ],
    },
    fallbacks=[
        community_settings_handler,
        back_to_admin_home_page_handler,
        admin_command,
        CallbackQueryHandler(back_to_choose_platform, r"^back_to_choose_platform$"),
    ],
)
