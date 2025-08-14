from telegram import Update, Chat
from telegram.ext import ContextTypes, MessageHandler, filters
from TeleClientSingleton import TeleClientSingleton
from accounts_manager.lang_dicts import *
import models
import logging

log = logging.getLogger(__name__)


async def create_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    community_id = update.effective_chat.id
    uid = update.effective_sender.id
    if (
        await TeleClientSingleton().get_permissions(entity=community_id, user=uid)
    ).is_admin:
        return

    with models.session_scope() as s:
        community = s.get(models.Community, community_id)
        if not s.get(models.User, uid):
            s.add(
                models.User(
                    user_id=uid,
                    username=update.effective_sender.username or "N/A",
                    name=update.effective_sender.full_name,
                    lang=community.lang,
                )
            )
            s.commit()

        try:
            await TeleClientSingleton().send_file(
                entity=uid,
                file=community.pic,
                caption=(
                    TEXTS[community.lang]["create_account_group_reply"].format(
                        update.effective_sender.full_name,
                        community.create_account_meta_data.wlcm.format(-uid, -uid),
                        community.create_account_meta_data.apk.format(-uid, -uid),
                        community.create_account_meta_data.reg.format(-uid, -uid),
                    )
                    + TEXTS[community.lang]["create_account_important_note"]
                ),
                link_preview=False,
                parse_mode="html",
            )
        except Exception as e:
            await TeleClientSingleton().send_message(
                entity=community_id,
                message=TEXTS[community.lang]["start_chat_first"],
            )
            return
        await TeleClientSingleton().send_message(
            entity=community_id,
            message=TEXTS[community.lang]["link_sent_in_private"],
        )


create_account_handler = MessageHandler(
    filters=(
        (filters.ChatType.GROUP | filters.ChatType.SUPERGROUP)
        & filters.Regex(
            r".*?([اإ]نشاء\s+حساب|حساب|[aA]ccount|[cC]reate\s+[aA]ccount|[Pp]oints?|نقاط)"
        )
    )
)
