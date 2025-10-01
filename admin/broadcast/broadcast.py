from telegram import Chat, Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)
from common.keyboards import (
    build_admin_keyboard,
    build_back_to_home_page_button,
    build_back_button,
)
from admin.broadcast.common import build_broadcast_keyboard, send_to
from common.back_to_home_page import back_to_admin_home_page_handler
from start import start_command, admin_command
import models
import asyncio
from custom_filters import Admin

(THE_MESSAGE, SEND_TO, USERS, CHAT_ID, COUNTRY_COMMUNITY, TOPIC) = range(6)


async def broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await update.callback_query.edit_message_text(
            text="أرسل الرسالة",
            reply_markup=InlineKeyboardMarkup(build_back_to_home_page_button()),
        )
        return THE_MESSAGE


async def get_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.message:
            context.user_data["the_message"] = update.message
            await update.message.reply_text(
                text="هل تريد إرسال الرسالة إلى:",
                reply_markup=build_broadcast_keyboard(),
            )
        else:
            await update.callback_query.edit_message_text(
                text="هل تريد إرسال الرسالة إلى:",
                reply_markup=build_broadcast_keyboard(),
            )
        return SEND_TO


back_to_the_message = broadcast_message


async def choose_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            target = update.callback_query.data
            context.user_data["target"] = target
        else:
            target = context.user_data["target"]
        back_buttons = [
            build_back_button("back_to_send_to"),
            build_back_to_home_page_button()[0],
        ]
        if target == "specific_users":
            await update.callback_query.edit_message_text(
                text="قم بإرسال آيديات المستخدمين الذين تريد إرسال الرسالة لهم سطراً سطراً.",
                reply_markup=InlineKeyboardMarkup(back_buttons),
            )
            return USERS
        elif target == "channel_or_group":
            await update.callback_query.edit_message_text(
                text="أرسل آيدي القناة/المجموعة",
                reply_markup=InlineKeyboardMarkup(back_buttons),
            )
            return CHAT_ID
        elif target == "country_community":
            with models.session_scope() as s:
                country_communities = s.query(models.CountryCommunity).all()
                keyboard = [
                    *[
                        [
                            InlineKeyboardButton(
                                text=c.name,
                                callback_data=f"broadcast_country_community_{c.id}",
                            )
                        ]
                        for c in country_communities
                    ],
                    *back_buttons,
                ]
                await update.callback_query.edit_message_text(
                    text="اختر المجمتع", reply_markup=InlineKeyboardMarkup(keyboard)
                )
            return COUNTRY_COMMUNITY

        with models.session_scope() as s:
            if target == "all_users":
                users = (
                    s.query(models.User)
                    .filter_by(is_admin=False, is_banned=False)
                    .all()
                )
            elif target == "all_admins":
                users = (
                    s.query(models.User).filter_by(is_admin=True, is_banned=False).all()
                )
            elif target == "everyone":
                users = s.query(models.User).filter_by(is_banned=False).all()

            users = [user.user_id for user in users]

            asyncio.create_task(
                send_to(
                    users=users,
                    context=context,
                )
            )
        await update.callback_query.edit_message_text(
            text="يقوم البوت بإرسال الرسائل الآن، يمكنك متابعة استخدامه بشكل طبيعي",
            reply_markup=build_admin_keyboard(),
        )

        return ConversationHandler.END


back_to_send_to = get_message


async def get_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        users = set(map(int, update.message.text.split("\n")))
        asyncio.create_task(send_to(users=users, context=context))
        await update.message.reply_text(
            text="يقوم البوت بإرسال الرسائل الآن، يمكنك متابعة استخدامه بشكل طبيعي.",
            reply_markup=build_admin_keyboard(),
        )
        return ConversationHandler.END


async def get_chat_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        chat_id = int(update.message.text)
        try:
            chat = await context.bot.get_chat(chat_id=chat_id)
        except:
            await update.message.reply_text(
                text="يجب أن يكون البوت مشتركاً في هذه القناة/المجموعة حتى يتمكن من النشر فيها"
            )
            return
        await send_to(users=[chat_id], context=context)
        await update.message.reply_text(
            text=f"تم نشر الرسالة في <b>{chat.title}</b> بنجاح ✅",
            reply_markup=build_admin_keyboard(),
        )
        return ConversationHandler.END


async def select_country_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        country_community_id = int(
            update.callback_query.data.replace("broadcast_country_community_", "")
        )
        with models.session_scope() as s:
            ccps = (
                s.query(models.CountryCommunityPlatform)
                .filter_by(country_community_id=country_community_id)
                .all()
            )
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=ccp.platform.name,
                            callback_data=f"broadcast_country_community_platform_{ccp.id}",
                        )
                    ]
                    for ccp in ccps
                ],
                build_back_button("back_to_choose_country_community"),
                build_back_to_home_page_button()[0],
            ]
            await update.callback_query.edit_message_text(
                text="اختر الموضوع",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        return TOPIC


back_to_choose_country_community = choose_users


async def select_topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        country_community_platform_id = int(
            update.callback_query.data.replace(
                "broadcast_country_community_platform_", ""
            )
        )
        with models.session_scope() as s:
            ccp = (
                s.query(models.CountryCommunityPlatform)
                .filter_by(id=country_community_platform_id)
                .first()
            )
            await send_to(
                users=[ccp.country_community_id], context=context, topic_id=ccp.topic_id
            )
            await update.message.reply_text(
                text=f"تم نشر الرسالة في موضوع <b>{ccp.platform.name}</b> بنجاح ✅",
                reply_markup=build_admin_keyboard(),
            )
        return ConversationHandler.END


broadcast_message_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            broadcast_message,
            "^broadcast$",
        )
    ],
    states={
        THE_MESSAGE: [
            MessageHandler(
                filters=(filters.TEXT & ~filters.COMMAND)
                | filters.PHOTO
                | filters.VIDEO
                | filters.AUDIO
                | filters.VOICE
                | filters.CAPTION,
                callback=get_message,
            )
        ],
        SEND_TO: [
            CallbackQueryHandler(
                callback=choose_users,
                pattern=r"^((all)|(specific))_((users)|(admins))$|^everyone$|^channel_or_group$",
            )
        ],
        USERS: [
            MessageHandler(
                filters=filters.Regex(r"^-?[0-9]+(?:\n-?[0-9]+)*$"),
                callback=get_users,
            ),
        ],
        CHAT_ID: [
            MessageHandler(
                filters=filters.Regex(r"^-?[0-9]+(?:\n-?[0-9]+)*$"),
                callback=get_chat_id,
            ),
        ],
        COUNTRY_COMMUNITY: [
            CallbackQueryHandler(
                select_country_community,
                r"^broadcast_country_community_",
            )
        ],
        TOPIC: [
            CallbackQueryHandler(
                select_topic,
                r"^broadcast_country_community_platform_",
            )
        ],
    },
    fallbacks=[
        back_to_admin_home_page_handler,
        start_command,
        admin_command,
        CallbackQueryHandler(back_to_the_message, r"^back_to_the_message$"),
        CallbackQueryHandler(back_to_send_to, r"^back_to_send_to$"),
        CallbackQueryHandler(back_to_send_to, r"^back_to_send_to$"),
    ],
    name="broadcast_conversation",
    persistent=True,
)
