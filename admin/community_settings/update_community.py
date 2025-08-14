from telegram import (
    Chat,
    Update,
    KeyboardButtonRequestChat,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    KeyboardButton,
)
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    CommandHandler,
    filters,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from common.keyboards import build_back_button, build_back_to_home_page_button
from admin.community_settings.community_settings import community_settings_handler
from admin.community_settings.keyboards import build_update_community_keyboard
from custom_filters import Admin
from start import admin_command
import models

(
    COMMUNITY,
    SHOW_DETAILS,
    UPDATE_GROUP_ID,
    UPDATE_COUNTRY,
    UPDATE_LANG,
    UPDATE_CURRENCY,
    UPDATE_PLATFORM,
) = range(7)


async def update_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
        return COMMUNITY


async def choose_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            if not update.callback_query.data.startswith("back"):
                platform_id = int(update.callback_query.data.replace("platform_", ""))
                context.user_data["platform_id"] = platform_id
            else:
                platform_id = context.user_data["platform_id"]
            communities = (
                s.query(models.Community).filter_by(platform_id=platform_id).all()
            )
            if not communities:
                await update.callback_query.answer(
                    text="لا توجد مجتمعات لهذه المنصة.",
                    show_alert=True,
                )
                return ConversationHandler.END
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            f"{c.id} ({c.country.value})",
                            callback_data=f"community_{c.id}",
                        )
                    ]
                    for c in communities
                ],
                build_back_button("back_to_choose_platform"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر المجتمع:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return COMMUNITY


back_to_choose_platform = update_community


async def choose_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.callback_query and update.callback_query.data.startswith("community"):
            community_id = int(update.callback_query.data.split("_")[-1])
            context.user_data["community_id"] = community_id
        else:
            community_id = context.user_data["community_id"]
        with models.session_scope() as s:
            community = s.get(models.Community, community_id)
            keyboard = [
                *build_update_community_keyboard(),
                build_back_button("back_to_select_community"),
                build_back_to_home_page_button()[0],
            ]
            if update.callback_query:
                await update.callback_query.edit_message_text(
                    text=str(community),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            else:
                if update.message.text == "/back":
                    await update.message.reply_text(
                        text="تم الرجوع",
                        reply_markup=ReplyKeyboardRemove(),
                    )
                await update.message.reply_text(
                    text=str(community),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            return SHOW_DETAILS


back_to_select_community = choose_platform


async def ask_update_group_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await update.callback_query.edit_message_text(
            text="اضغط على الزر أدناه لاختيار المجموعة أو /back للعودة.",
            reply_markup=ReplyKeyboardMarkup.from_button(
                KeyboardButton(
                    text="اختيار المجموعة 👥",
                    request_chat=KeyboardButtonRequestChat(
                        request_id=7, chat_is_channel=False
                    ),
                ),
                one_time_keyboard=True,
            ),
        )
        return UPDATE_GROUP_ID


async def save_update_group_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.message.chat_shared:
            new_group_id = update.message.chat_shared.chat_id
        else:
            new_group_id = update.message.text.strip()
        try:
            community_chat = await context.bot.get_chat(chat_id=new_group_id)
        except Exception as e:
            await update.message.reply_text(
                text="لا يمكنني العثور على هذه المجموعة أو ليس لدي صلاحية لرؤيتها. تأكد أن البوت عضو في المجموعة."
            )
            return
        with models.session_scope() as s:
            community = s.get(models.Community, context.user_data["community_id"])
            community.group_id = new_group_id
            community.name = community_chat.title
        await update.message.reply_text(
            text="تم تحديث ID المجموعة بنجاح ✅",
            reply_markup=ReplyKeyboardRemove(),
        )
        return await choose_community(update, context)


async def ask_update_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        text=c.value,
                        callback_data=f"update_community_country_{c.name}",
                    )
                ]
                for c in models.Country
            ],
            build_back_button("back_to_details"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر الدولة الجديدة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_COUNTRY


async def save_update_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_country = update.callback_query.data.split("_")[-1]
        with models.session_scope() as s:
            community = s.get(models.Community, context.user_data["community_id"])
            community.country = new_country
        await update.callback_query.answer(
            text="تم تحديث الدولة بنجاح ✅",
            show_alert=True,
        )
        return await choose_community(update, context)


async def ask_update_lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        lang.value,
                        callback_data=f"update_community_lang_{lang.name}",
                    )
                ]
                for lang in models.Language
            ],
            build_back_button("back_to_details"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر اللغة الجديدة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_LANG


async def save_update_lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_lang = update.callback_query.data.split("_")[-1]
        with models.session_scope() as s:
            community = s.get(models.Community, context.user_data["community_id"])
            community.lang = new_lang
        await update.callback_query.answer(
            text="تم تحديث اللغة بنجاح ✅",
            show_alert=True,
        )
        return await choose_community(update, context)


async def ask_update_currency(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        currency.value,
                        callback_data=f"update_community_currency_{currency.name}",
                    )
                ]
                for currency in models.Currency
            ],
            build_back_button("back_to_details"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر العملة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_LANG


async def save_update_currency(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_currency = update.callback_query.data.split("_")[-1]
        with models.session_scope() as s:
            community = s.get(models.Community, context.user_data["community_id"])
            community.currency = new_currency
        await update.callback_query.answer(
            text="تم تحديث العملة بنجاح ✅",
            show_alert=True,
        )
        return await choose_community(update, context)


async def ask_update_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            platforms = s.query(models.Platform).all()
            buttons = [
                [
                    InlineKeyboardButton(
                        p.name,
                        callback_data=f"update_community_platform_{p.id}",
                    )
                ]
                for p in platforms
            ]
        keyboard = [
            *buttons,
            build_back_button("back_to_details"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر المنصة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_PLATFORM


async def save_update_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_platform_id = int(update.callback_query.data.split("_")[-1])
        with models.session_scope() as s:
            community = s.get(models.Community, context.user_data["community_id"])
            community.platform_id = new_platform_id
        await update.callback_query.answer(
            text="تم تحديث العملة بنجاح ✅",
            show_alert=True,
        )
        return await choose_community(update, context)


back_to_details = choose_community

update_community_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            update_community,
            r"^update_community$",
        )
    ],
    states={
        COMMUNITY: [
            CallbackQueryHandler(
                choose_community,
                r"^community_-?[0-9]+$",
            ),
        ],
        SHOW_DETAILS: [
            CallbackQueryHandler(
                ask_update_group_id,
                r"^update_group_id$",
            ),
            CallbackQueryHandler(
                ask_update_country,
                r"^update_country$",
            ),
            CallbackQueryHandler(
                ask_update_lang,
                r"^update_lang$",
            ),
            CallbackQueryHandler(
                ask_update_platform,
                r"^update_community_platform$",
            ),
        ],
        UPDATE_GROUP_ID: [
            MessageHandler(
                filters=filters.Regex(r"^-?[0-9]+$"),
                callback=save_update_group_id,
            ),
            MessageHandler(
                filters=filters.ChatType.PRIVATE & filters.StatusUpdate.CHAT_SHARED,
                callback=save_update_group_id,
            ),
        ],
        UPDATE_COUNTRY: [
            CallbackQueryHandler(
                save_update_country,
                r"^update_community_country_",
            ),
        ],
        UPDATE_LANG: [
            CallbackQueryHandler(
                save_update_lang,
                r"^update_community_lang_",
            ),
        ],
        UPDATE_CURRENCY: [
            CallbackQueryHandler(
                save_update_currency,
                r"^update_community_currency_",
            ),
        ],
        UPDATE_PLATFORM: [
            CallbackQueryHandler(
                save_update_platform,
                r"^update_community_platform_",
            ),
        ],
    },
    fallbacks=[
        community_settings_handler,
        admin_command,
        back_to_admin_home_page_handler,
        CallbackQueryHandler(back_to_details, r"^back_to_details$"),
        CallbackQueryHandler(back_to_choose_platform, r"^back_to_choose_platform$"),
        CallbackQueryHandler(back_to_select_community, r"^back_to_select_community$"),
        CommandHandler("back", back_to_details),
    ],
)
