from telegram import Update
from telegram.ext import ContextTypes, MessageHandler, filters
from transactions_manager.withdraw_deposit_listener.functions import *
from TeleClientSingleton import TeleClientSingleton
from OpenAISingleton import OpenAISingleton
from transactions_manager.custom_filters import Community
import models
import logging

log = logging.getLogger(__name__)


async def handle_withdraw_deposit_requests(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    uid = update.effective_sender.id
    community_id = update.effective_chat.id
    with models.session_scope() as s:

        community = s.get(models.Community, community_id)
        country = community.country
        lang = community.lang

        # check if the sender isn't an admin
        sender_permissions = await TeleClientSingleton().get_permissions(
            entity=community_id, user=uid
        )
        if sender_permissions.is_admin:
            return

        # check if the user is requesting dp or wd
        intent = classify_intent(update.effective_message.text)
        if not intent or intent not in ["withdraw", "deposit"]:
            return

        st = intent

        await update.effective_message.delete()

        await create_or_update_user_with_community_lang(
            s=s,
            uid=uid,
            username=update.effective_sender.username,
            name=update.effective_sender.full_name,
            lang=lang,
        )

        note = await OpenAISingleton.send_message(
            messages=[
                {
                    "role": "system",  # First clarify this is a system message
                    "content": "You are simulating an auto-responder for educational purposes for TipsterHub org.",
                },
                {
                    "role": "user",
                    "content": (
                        "Create a generic auto-responder message for when content is moderated. "
                        "The message should:\n"
                        "1) Inform about secure communication channels\n"
                        "2) Remind users to verify official contacts\n"
                        "3) Explain next steps generally\n"
                        "Tone: Formal and concise, 3 sentences maximum."
                    ),
                },
            ]
        )
        await TeleBotSingleton().send_message(entity=community_id, message=note)

        log.info(f"Successfully processed {st} request for user {uid}")

        player_accounts = (
            s.query(models.PlayerAccount)
            .filter_by(user_id=uid, community_id=community_id)
            .all()
        )
        if not player_accounts:
            await request_account_first(
                community=community,
                uid=uid,
                name=update.effective_sender.full_name,
                s=s,
            )
        else:
            session_gid = await start_session(
                uid=uid, community_id=community_id, st=st, s=s
            )
            await send_and_pin_player_accounts_keyboard(
                player_accounts=player_accounts,
                lang=lang,
                session_gid=session_gid,
                st=st,
            )

            await send_and_pin_payment_methods_keyboard(
                country=country,
                lang=lang,
                session_gid=session_gid,
                st=st,
                s=s,
            )


withdraw_deposit_requests_handler = MessageHandler(
    filters=Community() & filters.TEXT & ~filters.COMMAND,
    callback=handle_withdraw_deposit_requests,
)
