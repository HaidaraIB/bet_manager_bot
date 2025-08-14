from telegram import (
    Chat,
    Update,
    ReplyKeyboardRemove,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    KeyboardButtonRequestChat,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    CallbackQueryHandler,
    CommandHandler,
    filters,
)
from common.keyboards import (
    build_admin_keyboard,
    build_back_button,
    build_back_to_home_page_button,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from admin.community_settings.community_settings import community_settings_handler
from start import admin_command
import models
from custom_filters import Admin

PLATFORM, GROUP_ID, COUNTRY, LANG, CURRENCY = range(5)


async def add_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            platforms = s.query(models.Platform).all()
            if not platforms:
                if update.callback_query:
                    await update.callback_query.answer(
                        text="لا توجد منصات متاحة. يرجى إضافة منصة أولاً.",
                        show_alert=True,
                    )
                elif update.message.text == "/back":
                    await update.message.reply_text(
                        text="تم الرجوع", reply_markup=ReplyKeyboardRemove()
                    )
                    await update.message.reply_text(
                        text="لا توجد منصات متاحة. يرجى إضافة منصة أولاً.",
                    )
                return ConversationHandler.END
            buttons = [
                [
                    InlineKeyboardButton(
                        p.name,
                        callback_data=f"platform_{p.id}",
                    )
                ]
                for p in platforms
            ]
        buttons.append(build_back_button("back_to_community_settings"))
        buttons.append(build_back_to_home_page_button()[0])
        if update.callback_query:
            await update.callback_query.edit_message_text(
                text="اختر المنصة:",
                reply_markup=InlineKeyboardMarkup(buttons),
            )
        elif update.message.text == "/back":
            await update.message.reply_text(
                text="تم الرجوع", reply_markup=ReplyKeyboardRemove()
            )
            await update.message.reply_text(
                text="اختر المنصة:", reply_markup=InlineKeyboardMarkup(buttons)
            )
        return PLATFORM


async def select_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            platform_id = int(update.callback_query.data.split("_")[1])
            context.user_data["platform_id"] = platform_id
        else:
            platform_id = context.user_data["platform_id"]
        await update.callback_query.delete_message()
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="اضغط على الزر أدناه لاختيار المجموعة أو /back للعودة إلى الخطوة السابقة.",
            reply_markup=ReplyKeyboardMarkup.from_button(
                KeyboardButton(
                    text="اختيار المجموعة 👥",
                    request_chat=KeyboardButtonRequestChat(
                        request_id=6, chat_is_channel=False
                    ),
                ),
                one_time_keyboard=True,
                resize_keyboard=True,
            ),
        )
        return GROUP_ID


back_to_select_platform = add_community


async def get_group_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query:
            if update.message.chat_shared:
                group_id = update.message.chat_shared.chat_id
                context.user_data["group_id"] = group_id
            else:
                group_id = int(update.message.text)
                context.user_data["group_id"] = group_id
            try:
                community = await context.bot.get_chat(chat_id=group_id)
                context.user_data["community_name"] = community.title
            except Exception as e:
                await update.message.reply_text(
                    text="لا يمكنني العثور على هذه المجموعة أو ليس لدي صلاحية لرؤيتها. تأكد أن البوت عضو في المجموعة."
                )
                return
            await update.message.reply_text(
                text="تم التعرف على المجموعة",
                reply_markup=ReplyKeyboardRemove(),
            )
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        text=c.value, callback_data=f"community_country_{c.name}"
                    )
                ]
                for c in models.Country
            ],
            build_back_button("back_to_get_group_id"),
            build_back_to_home_page_button()[0],
        ]
        await update.message.reply_text(
            text="اختر الدولة",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return COUNTRY


back_to_get_group_id = select_platform


async def select_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            context.user_data["country"] = update.callback_query.data.split("_")[-1]
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        lang.value,
                        callback_data=f"community_lang_{lang.name}",
                    )
                ]
                for lang in models.Language
            ],
            build_back_button("back_to_get_country"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر اللغة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return LANG


back_to_get_country = get_group_id


async def select_lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            context.user_data["lang"] = update.callback_query.data.replace(
                "community_lang_", ""
            )
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        currency.value,
                        callback_data=f"community_currency_{currency.name}",
                    )
                ]
                for currency in models.Currency
            ],
            build_back_button("back_to_get_lang"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر العملة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return CURRENCY


back_to_get_lang = select_country


async def select_currency(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        currency = update.callback_query.data.replace("community_currency_", "")
        with models.session_scope() as s:
            community = (
                s.query(models.Community)
                .filter_by(id=context.user_data["group_id"])
                .first()
            )
            if community:
                await update.callback_query.answer(
                    text="هذا المجتمع موجود بالفعل ❗️",
                    show_alert=True,
                )
            community = models.Community(
                id=context.user_data["group_id"],
                name=context.user_data["community_name"],
                platform_id=context.user_data["platform_id"],
                country=context.user_data["country"],
                lang=models.Language[context.user_data["lang"]],
                currency=currency,
            )
            s.add(community)
        await update.callback_query.edit_message_text(
            text="تمت إضافة المجتمع بنجاح ✅",
            reply_markup=build_admin_keyboard(),
        )
        return ConversationHandler.END


add_community_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            add_community,
            r"^add_community$",
        )
    ],
    states={
        PLATFORM: [
            CallbackQueryHandler(
                select_platform,
                r"^platform_[0-9]+$",
            ),
        ],
        GROUP_ID: [
            MessageHandler(
                filters=filters.Regex(r"^-?[0-9]+$"),
                callback=get_group_id,
            ),
            MessageHandler(
                filters=filters.ChatType.PRIVATE & filters.StatusUpdate.CHAT_SHARED,
                callback=get_group_id,
            ),
        ],
        COUNTRY: [
            CallbackQueryHandler(
                select_country,
                r"^community_country_",
            )
        ],
        LANG: [
            CallbackQueryHandler(
                select_lang,
                r"^community_lang_",
            )
        ],
        CURRENCY: [
            CallbackQueryHandler(
                select_currency,
                r"community_currency_",
            )
        ],
    },
    fallbacks=[
        community_settings_handler,
        admin_command,
        back_to_admin_home_page_handler,
        CallbackQueryHandler(back_to_get_country, r"^back_to_get_country$"),
        CallbackQueryHandler(back_to_get_group_id, r"^back_to_get_group_id$"),
        CallbackQueryHandler(back_to_get_lang, r"^back_to_get_lang$"),
        CommandHandler("back", back_to_select_platform),
    ],
)
