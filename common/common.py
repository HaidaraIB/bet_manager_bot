from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes
from common.keyboards import build_request_buttons
import os
import uuid
from datetime import datetime, timezone


def check_hidden_keyboard(context: ContextTypes.DEFAULT_TYPE):
    if (
        not context.user_data.get("request_keyboard_hidden", None)
        or not context.user_data["request_keyboard_hidden"]
    ):
        context.user_data["request_keyboard_hidden"] = False
        request_buttons = build_request_buttons()
        reply_markup = ReplyKeyboardMarkup(request_buttons, resize_keyboard=True)
    else:
        reply_markup = ReplyKeyboardRemove()
    return reply_markup


def now_iso(tz=None) -> datetime:
    if not tz:
        return datetime.now(timezone.utc)
    return datetime.now(tz)


def format_float(f: float):
    return f"{float(f):,.2f}".rstrip("0").rstrip(".")


def format_datetime(dt: datetime):
    return dt.strftime("%Y-%m-%d %I:%M %p").lower()


def uuid_generator():
    return uuid.uuid4().hex


def create_folders():
    os.makedirs("data", exist_ok=True)
