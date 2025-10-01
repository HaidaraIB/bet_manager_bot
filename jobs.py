from telegram.ext import ContextTypes
from OpenAISingleton import OpenAISingleton
import logging
import models

log = logging.getLogger(__name__)


# TODO
async def send_periodic_topic_messages(context: ContextTypes.DEFAULT_TYPE):
    with models.session_scope() as s:
        note = await OpenAISingleton.send_message(
            messages=[
                {
                    "role": "user",
                    "content": "system",
                }
            ],
        )
        await context.bot.send_message(
            chat_id="chat_id",
            text=note,
        )
