from telegram import Update
from telegram.ext import ContextTypes, MessageHandler, filters
from TeleClientSingleton import TeleClientSingleton
from OpenAISingleton import OpenAISingleton
import pandas as pd
from common.lang_dicts import *
from Config import Config
from datetime import datetime
import io
import logging
import json
import models

log = logging.getLogger(__name__)


async def handle_excel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != Config.ACCOUNTS_GROUP_ID:
        return
    file = await update.message.document.get_file()

    # Download the file as bytes
    excel_data = io.BytesIO()
    await file.download_to_memory(out=excel_data)
    excel_data.seek(0)  # Reset pointer to start of file

    # Read Excel using pandas
    try:
        df = pd.read_excel(excel_data)

        # Convert to text (CSV or JSON)
        data_str = df.to_csv(index=False)

        # Send to OpenAI for analysis
        data = await OpenAISingleton.send_message(
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful data analyst.",
                },
                {
                    "role": "user",
                    "content": (
                        f"Analyze this data:\n"
                        f"{data_str}\n"
                        "And respond ONLY with a JSON I can deal with\n"
                        "the JSON format I want:\n\n"
                        """
                        {
                            "metadata": {
                                "time_interval": {
                                    "start": "...",  // in ISO format
                                    "end": "..."     // in ISO format
                                },
                                "currency": "...",
                                "website_id": "...",
                                "campaign": "...",
                                "media_id": "...",
                                "affiliate_id": ..., // int
                                "new_players_only": ..., // bool
                                "non_depositing_players_only": ..., // bool
                                "generation_date": "..."  // in ISO format
                            },
                            "players": [
                                {
                                    "number": ..., // int
                                    "website_id": ..., // int
                                    "website": "...",
                                    "media_id": ..., // int
                                    "subid": ..., // int
                                    "click_id": ..., // int
                                    "player_id": ..., // int
                                    "registration_date": "...",  // in ISO format
                                    "country": "...", // either syr or uae
                                    "sum_of_all_deposits": ..., // int
                                    "total_bet_amount": ..., // int
                                    "bonus_amount": ..., // int
                                    "company_profit": ..., // int
                                    "rs": ..., // int
                                    "cpa": ..., // int
                                    "commission_amount": ..., // int
                                    "hold_time": ..., // int
                                    "blocked": ... // bool
                                }
                                ...
                            ],
                            "summary": {
                                "total_players": ..., // int
                                "total_deposits": ..., // int
                                "total_bets": ..., // int
                                "total_bonuses": ..., // int
                                "total_profit": ... // int
                            }
                        }
                        """
                    ),
                },
            ],
        )
        if "```json" in data:
            data = data.split("```json")[1].split("```")[0]
        parsed_data = json.loads(data)
        with models.session_scope() as s:
            for player in parsed_data["players"]:
                if isinstance(player["subid"], int) and isinstance(
                    player["player_id"], int
                ):
                    existing_account = s.get(models.PlayerAccount, player["player_id"])
                    if not existing_account:
                        player["subid"] = abs(player["subid"])
                        user = s.get(models.User, player["subid"])
                        user_accounts = (
                            s.query(models.PlayerAccount)
                            .filter_by(user_id=player["subid"])
                            .all()
                        )
                        if len(user_accounts) == 0:
                            s.add(
                                models.PlayerAccount(
                                    user_id=player["subid"],
                                    account_number=player["player_id"],
                                    country=player["country"],
                                    registration_date=datetime.fromisoformat(
                                        player["registration_date"]
                                    ),
                                )
                            )
                            s.commit()
                            try:
                                await TeleClientSingleton().send_message(
                                    entity=player["subid"],
                                    message=TEXTS[user.lang][
                                        "account_link_success"
                                    ].format(player["player_id"]),
                                    parse_mode="html",
                                )
                            except ValueError:
                                await update.message.reply_text(
                                    text=f"خطأ في أرسال رسالة ربط الحساب {player['player_id']} إلى المستخدم <code>{player['subid']}</code>"
                                )
        await update.message.reply_text(text="تم ✅")
    except Exception as e:
        log.error(f"Error processing Excel: {e}")


handle_excel_handler = MessageHandler(
    filters=(
        filters.Document.FileExtension("xlsx")
        | filters.Document.FileExtension("xls")
        | filters.Document.FileExtension("xlsm")
    ),
    callback=handle_excel,
)
