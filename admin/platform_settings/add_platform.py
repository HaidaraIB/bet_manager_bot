from telegram import Chat, Update, InlineKeyboardMarkup, InlineKeyboardButton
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
    build_keyboard,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from admin.platform_settings.platform_settings import platform_settings_handler
from start import admin_command
import models
from custom_filters import Admin
import sqlalchemy as sa

NAME, CREATE_ACCOUNT_POLICY, DP_WD_POLICY, POSTS_PERCENTAGE, COUNTRY_COMMUNITIES = (
    range(5)
)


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
        if update.message:
            platform_name = update.message.text
            context.user_data["platform_name"] = platform_name
        else:
            platform_name = context.user_data["platform_name"]
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_name)
            if platform:
                await update.message.reply_text(text="هذه المنصة موجودة بالفعل ❗️")
                return
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        p.value,
                        callback_data=f"platform_db_wd_policy_{p.name}",
                    )
                ]
                for p in models.DpWdPolicy
            ],
            build_back_button("back_to_get_name"),
            build_back_to_home_page_button()[0],
        ]
        if update.message:
            await update.message.reply_text(
                text="اختر سياسة السحب والإيداع لهذه المنصة",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        else:
            await update.callback_query.edit_message_text(
                text="اختر سياسة السحب والإيداع لهذه المنصة",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        return DP_WD_POLICY


back_to_get_name = add_platform


async def select_dp_wd_policy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            db_wd_policy = update.callback_query.data.replace(
                "platform_db_wd_policy_", ""
            )
            context.user_data["db_wd_policy"] = db_wd_policy
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        p.value,
                        callback_data=f"platform_create_account_policy_{p.name}",
                    )
                ]
                for p in models.CreateAccountPolicy
            ],
            build_back_button("back_to_select_dp_wd_policy"),
            build_back_to_home_page_button()[0],
        ]
        if update.message:
            await update.message.reply_text(
                text="اختر سياسة انشاء الحسابات لهذه المنصة",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        else:
            await update.callback_query.edit_message_text(
                text="اختر سياسة انشاء الحسابات لهذه المنصة",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        return CREATE_ACCOUNT_POLICY


back_to_select_dp_wd_policy = get_name


async def select_create_account_policy(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            create_account_policy = update.callback_query.data.replace(
                "platform_create_account_policy", ""
            )
            context.user_data["create_account_policy"] = create_account_policy
        with models.session_scope() as s:
            sponcorship_available = (
                s.query(sa.func.sum(models.Platform.posts_percentage)).scalar() or 0
            )

            if sponcorship_available == 100:
                context.user_data["posts_percentage"] = 0
                context.user_data["platform_country_communities"] = []

                await display_country_communities(
                    update, context, "back_to_get_dp_wd_policy"
                )

                return COUNTRY_COMMUNITIES

            context.user_data["sponcorship_available"] = 100 - sponcorship_available

        keyboard = [
            [
                InlineKeyboardButton(
                    text="تخطي ⬅️",
                    callback_data="skip_posts_percentage",
                )
            ]
        ]
        keyboard.append(build_back_button("back_to_select_create_account_policy"))
        keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text=f"حدد نسبة المنشورات لهذه الشركة (للشركات الراعية فقط) متوفر <code>{100 - sponcorship_available}</code>",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return POSTS_PERCENTAGE


back_to_select_create_account_policy = select_dp_wd_policy


async def get_posts_percentage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.message:
            posts_percentage = float(update.message.text)
            if posts_percentage > context.user_data["sponcorship_available"]:
                await update.message.reply_text(
                    text=f"النسبة المرسلة أكبر من النسبة المتوفرة <code>{context.user_data['sponcorship_available']}</code>"
                )
                return
            context.user_data["posts_percentage"] = posts_percentage
            context.user_data["platform_country_communities"] = []
        elif update.callback_query.data.startswith("skip"):
            context.user_data["posts_percentage"] = 0
            context.user_data["platform_country_communities"] = []

        await display_country_communities(
            update, context, "back_to_get_posts_percentage"
        )

        return COUNTRY_COMMUNITIES


async def toggle_country_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        country_community_id = int(update.callback_query.data.split("_")[-1])
        if country_community_id in context.user_data["platform_country_communities"]:
            context.user_data["platform_country_communities"].remove(
                country_community_id
            )
        else:
            context.user_data["platform_country_communities"].append(
                country_community_id
            )
        await display_country_communities(
            update=update,
            context=context,
            back_button_data=(
                "back_to_get_dp_wd_policy"
                if context.user_data["sponcorship_available"] == 0
                else "back_to_get_posts_percentage"
            ),
        )
        return COUNTRY_COMMUNITIES


async def display_country_communities(
    update: Update, context: ContextTypes.DEFAULT_TYPE, back_button_data: str
):
    with models.session_scope() as s:
        country_communities = s.query(models.CountryCommunity).all()
        keyboard = build_keyboard(
            columns=1,
            texts=[
                f"{c.name} {'🟢' if c.id in context.user_data['platform_country_communities'] else '🔴'}"
                for c in country_communities
            ],
            buttons_data=[
                f"platform_country_community_{c.id}" for c in country_communities
            ],
        )
        keyboard.append(
            [
                InlineKeyboardButton(
                    text="تم ✅",
                    callback_data="platform_country_community_toggle_done",
                )
            ]
        )
        keyboard.append(build_back_button(back_button_data))
        keyboard.append(build_back_to_home_page_button()[0])
    if update.message:
        await update.message.reply_text(
            text="اختر المجتمعات 👥",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    else:
        await update.callback_query.edit_message_text(
            text="اختر المجتمعات 👥",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


back_to_get_posts_percentage = select_create_account_policy


async def platform_country_community_toggle_done(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        platform_name = context.user_data["platform_name"]
        country_communities = context.user_data["platform_country_communities"]
        with models.session_scope() as s:
            platform = models.Platform(
                name=platform_name,
                is_sponsor=context.user_data["posts_percentage"] != 0,
                posts_percentage=context.user_data["posts_percentage"],
                create_account_policy=context.user_data["create_account_policy"],
                dp_wd_policy=context.user_data["db_wd_policy"]
            )
            s.add(platform)
            s.commit()
            for country_community_id in country_communities:
                topic = await context.bot.create_forum_topic(
                    chat_id=country_community_id, name=platform_name
                )
                country_community_platform = models.CountryCommunityPlatform(
                    country_community_id=country_community_id,
                    platform_id=platform.id,
                    topic_id=topic.message_thread_id,
                )
                s.add(country_community_platform)
        await update.callback_query.edit_message_text(
            text="تمت إضافة المنصة بنجاح وإنشاء مواضيع لها في المجتمعات المختارة ✅",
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
        CREATE_ACCOUNT_POLICY: [
            CallbackQueryHandler(
                select_create_account_policy,
                r"^platform_create_account_policy_",
            )
        ],
        DP_WD_POLICY: [
            CallbackQueryHandler(
                select_dp_wd_policy,
                r"^platform_dp_wd_policy_",
            )
        ],
        POSTS_PERCENTAGE: [
            MessageHandler(
                filters=filters.Regex(r"^[0-9]+$"),
                callback=get_posts_percentage,
            ),
            CallbackQueryHandler(get_posts_percentage, r"^skip_posts_percentage$"),
        ],
        COUNTRY_COMMUNITIES: [
            CallbackQueryHandler(
                toggle_country_community,
                r"platform_country_community_-?[0-9]+$",
            ),
            CallbackQueryHandler(
                platform_country_community_toggle_done,
                r"platform_country_community_toggle_done$",
            ),
        ],
    },
    fallbacks=[
        platform_settings_handler,
        admin_command,
        back_to_admin_home_page_handler,
        CallbackQueryHandler(back_to_get_name, r"^back_to_get_name$"),
        CallbackQueryHandler(
            back_to_select_dp_wd_policy, r"^back_to_select_dp_wd_policy$"
        ),
        CallbackQueryHandler(
            back_to_select_create_account_policy,
            r"^back_to_select_create_account_policy$",
        ),
        CallbackQueryHandler(
            back_to_get_posts_percentage, r"^back_to_get_posts_percentage$"
        ),
    ],
)
