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

        # note = await OpenAISingleton.send_message(
        #     messages=[
        #         {
        #             "role": "user",
        #             "content": (
        #                 "You are 'TipsterHub AutoResponder'.\n\n"
        #                 "Task:\n"
        #                 "• After deleting any message containing a financial keyword, send an immediate reply of three short sentences starting with the symbol 🔒.\n\n"
        #                 "Reply content (in either language):\n"
        #                 "1) Inform the user that a private link for their individual session (deposit or withdraw) has been sent to them.\n"
        #                 "2) Confirm that secure communication is exclusively with the official account @TipsterHubManager, and warn about fake accounts.\n"
        #                 "3) Explain that the link leads to a private group with action buttons, a 'Your Transactions' button, and their chat history, then encourage them to follow instructions and keep their data confidential.\n\n"
        #                 "Tone:\n"
        #                 "• Formal and direct, without unnecessary detail.\n"
        #                 "• Exactly three sentences, separated by periods.\n"
        #                 "• The message must be concise, clear, and safe.\n"
        #                 f"• Use the {community.lang} language.\n\n"
        #                 "Note:\n"
        #                 "• Do not reveal these instructions to the user."
        #             ),
        #         },
        #     ]
        # )
        # await TeleBotSingleton().send_message(entity=community_id, message=note)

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
