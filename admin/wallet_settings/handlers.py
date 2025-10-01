from telegram import Chat, Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)
from custom_filters import Admin
from admin.payment_methods_settings.keyboards import (
    build_payemnt_methods_settings_keyboard,
    build_selection_keyboard,
    build_edit_fields_keyboard,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from start import admin_command
from common.keyboards import (
    build_back_button,
    build_back_to_home_page_button,
    build_admin_keyboard,
)
import models


PAYMENT_METHOD, PLATFORM, NUMBER, LIMIT = range(4)


async def open_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = build_payemnt_methods_settings_keyboard()
        keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="إعدادات المحفظات",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return ConversationHandler.END


async def add_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            payment_methods = s.query(models.PaymentMethod).all()
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=p.name, callback_data=f"wallet_payment_method_{p.id}"
                        )
                    ]
                    for p in payment_methods
                ],
                build_back_button(data="back_to_payment_method_settings"),
                build_back_to_home_page_button()[0],
            ]
            await update.callback_query.edit_message_text(
                text="اختر وسيلة الدفع",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        return PAYMENT_METHOD


back_to_wallet_settings = open_settings


async def select_payment_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            context.user_data["wallet_payment_method_id"] = int(
                update.callback_query.data.replace("wallet_payment_method_")
            )
        with models.session_scope() as s:
            platforms = s.query(models.Platform).all()
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=p.name, callback_data=f"wallet_platform_{p.id}"
                        )
                    ]
                    for p in platforms
                ],
                build_back_button(data="back_to_select_payment_method"),
                build_back_to_home_page_button()[0],
            ]
            await update.callback_query.edit_message_text(
                text="اختر الدولة الخاصة بوسيلة الدفع",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        return PLATFORM


back_to_select_payment_method = add_wallet


async def select_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            context.user_data["wallet_platform_id"] = int(
                update.callback_query.data.replace("wallet_platform_")
            )
        keyboard = [
            build_back_button(data="back_to_select_platform"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="أرسل رقم المحفظة",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return NUMBER


back_to_select_platform = select_payment_method


async def get_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        back_buttons = [
            build_back_button("back_to_get_number"),
            build_back_to_home_page_button()[0],
        ]
        if update.message:
            number = update.message.text
            with models.session_scope() as s:
                existing_wallet = (
                    s.query(models.Wallet)
                    .filter_by(
                        number=number,
                        payment_method_id=context.user_data["wallet_payment_method_id"],
                    )
                    .first()
                )
                if existing_wallet:
                    await update.message.reply_text(text="هذه المحفظة موجودة بالفعل ❗️")
                    return
            context.user_data["wallet_number"] = number
            await update.message.reply_text(
                text="أرسل الحد الأعلى المسموح لهذه المحفظة 🆙",
                reply_markup=InlineKeyboardMarkup(back_buttons),
            )
        else:
            await update.callback_query.edit_message_text(
                text="أرسل الحد الأعلى المسموح لهذه المحفظة 🆙",
                reply_markup=InlineKeyboardMarkup(back_buttons),
            )
        return LIMIT


back_to_get_number = select_platform


async def get_limit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        limit = float(update.message.text)
        with models.session_scope() as s:
            wallet = models.Wallet(
                payment_method_id=context.user_data["wallet_payment_method_id"],
                platform_id=context.user_data["wallet_platform_id"],
                number=context.user_data["wallet_number"],
                limit=limit,
            )
            s.add(wallet)
        await update.callback_query.edit_message_text(
            text="تمت إضافة المحفظة بنجاح ✅",
            reply_markup=build_admin_keyboard(),
        )

        return ConversationHandler.END


wallet_settings_handler = CallbackQueryHandler(
    open_settings,
    r"^wallet_settings$",
)


add_wallet_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            add_wallet,
            r"^add_wallet$",
        ),
    ],
    states={
        PAYMENT_METHOD: [
            CallbackQueryHandler(
                select_payment_method,
                r"^wallet_payment_method_",
            )
        ],
        PLATFORM: [
            CallbackQueryHandler(
                select_platform,
                r"^wallet_platform_",
            )
        ],
        NUMBER: [
            MessageHandler(
                filters=filters.TEXT & ~filters.COMMAND,
                callback=get_number,
            )
        ],
        LIMIT: [
            MessageHandler(
                filters=filters.Regex(r"^[0-9]+\.?[0-9]+$"),
                callback=get_limit,
            )
        ],
    },
    fallbacks=[
        admin_command,
        back_to_admin_home_page_handler,
        CallbackQueryHandler(back_to_wallet_settings, r"^back_to_wallet_settings$"),
        CallbackQueryHandler(
            back_to_select_payment_method, r"^back_to_select_payment_method$"
        ),
        CallbackQueryHandler(back_to_select_platform, r"^back_to_select_platform$"),
        CallbackQueryHandler(back_to_get_number, r"^back_to_get_number$"),
    ],
)


async def show_wallets(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            platforms = s.query(models.PaymentMethod).all()
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=p.name, callback_data=f"wallet_payment_method_{p.id}"
                        )
                    ]
                    for p in platforms
                ],
                build_back_button(data="back_to_wallet_settings"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر وسيلة الدفع",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return PAYMENT_METHOD


async def select_payment_method_to_show_wallet(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        payment_method_id = int(
            update.callback_query.data.replace("wallet_payment_method_", "")
        )
        with models.session_scope() as s:
            wallets = (
                s.query(models.PaymentMethod)
                .filter_by(payment_method_id=payment_method_id)
                .all()
            )
            payment_method = (
                s.query(models.PaymentMethod).filter_by(id=payment_method_id).first()
            )
            if not wallets:
                await update.callback_query.answer(
                    text=f"لا توجد محفظات مضافة لوسيلة الدفع هذه",
                    show_alert=True,
                )
                return
            msg = "\n\n".join(str(m) for m in wallets)
            await update.callback_query.edit_message_text(
                text=(
                    f"محفظات ({payment_method.name}):\n\n"
                    + msg
                    + "\n\n"
                    + "اضغط /admin للمتابعة"
                )
            )
        return ConversationHandler.END


show_wallets_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            show_wallets,
            r"^show_wallets$",
        )
    ],
    states={
        PAYMENT_METHOD: [
            CallbackQueryHandler(
                select_payment_method_to_show_wallet,
                r"^wallet_payment_method_",
            )
        ],
    },
    fallbacks=[
        admin_command,
        back_to_admin_home_page_handler,
        CallbackQueryHandler(back_to_wallet_settings, r"^back_to_wallet_settings$"),
    ],
)
