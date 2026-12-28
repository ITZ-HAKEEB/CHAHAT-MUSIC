# =======================================================
# JOIN REQUEST -> PRIVATE WELCOME
# Adapted for CHAHAT-MUSIC / Vampire
# =======================================================

import html
import logging

from pyrogram import enums
from pyrogram.types import (
    ChatJoinRequest,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from Vampire import app, config, lang

LOGGER = logging.getLogger(__name__)


@app.on_chat_join_request()
async def join_request_welcome(client, request: ChatJoinRequest):
    """Send a private welcome message to users who request to join a chat."""
    user = request.from_user
    if not user:
        return

    # Telegram provides user_chat_id for private contact during the join-request window.
    user_chat_id = getattr(request, "user_chat_id", None) or user.id

    try:
        try:
            language = await lang.get_lang(request.chat.id)
        except Exception:
            language = {}

        group_title = html.escape(request.chat.title or "this group")
        caption = (
            f"<b>❏ Welcome, {user.mention} 🇮🇳</b>\n\n"
            f"Your request to join <b>{group_title}</b> has been received. ✅\n\n"
            f"Enjoy unlimited music and vibes! 🎧\n\n"
            f"❏ High-quality music 🎶\n"
            f"❏ Fast and smooth playback ♡\n"
            f"❏ Stable music experience ✨\n\n"
            f"Use /start to begin."
        )

        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        text=language.get("S_B_5", "Updates"),
                        url=config.SUPPORT_CHANNEL,
                    ),
                    InlineKeyboardButton(
                        text=language.get("S_B_9", "Support"),
                        url=config.SUPPORT_CHAT,
                    ),
                ]
            ]
        )

        if getattr(config, "START_IMG", None):
            await client.send_photo(
                chat_id=user_chat_id,
                photo=config.START_IMG,
                caption=caption,
                parse_mode=enums.ParseMode.HTML,
                reply_markup=keyboard,
            )
        else:
            await client.send_message(
                chat_id=user_chat_id,
                text=caption,
                parse_mode=enums.ParseMode.HTML,
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )

        LOGGER.info(
            "Join-request welcome sent to user %s for chat %s",
            user.id,
            request.chat.id,
        )
    except Exception:
        LOGGER.exception(
            "Failed to send join-request welcome to user %s for chat %s",
            user.id,
            request.chat.id,
        )
