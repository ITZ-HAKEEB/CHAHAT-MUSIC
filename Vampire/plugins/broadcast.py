# Copyright (c) 2025 AnonymousX1025
# Licensed under the MIT License.
# This file is part of AnonXMusic


import asyncio
from io import BytesIO

from pyrogram import errors, filters, types

from Vampire import app, db, lang


broadcasting = asyncio.Lock()


@app.on_message(filters.command(["broadcast"]) & app.sudoers)
@lang.language()
async def _broadcast(_, message: types.Message):
    if not message.reply_to_message:
        return await message.reply_text(message.lang["gcast_usage"])

    if broadcasting.locked():
        return await message.reply_text(message.lang["gcast_active"])

    command = message.command or []
    options = set(command[1:])
    copy_message = "-copy" in options

    sent = await message.reply_text(message.lang["gcast_start"])
    try:
        # Group broadcasts only use negative Telegram chat IDs.
        # This prevents user IDs accidentally stored in the chats collection
        # from being treated as groups.
        groups = set()
        users = set()

        if "-nochat" not in options:
            groups = {
                int(chat_id)
                for chat_id in await db.get_chats()
                if int(chat_id) < 0
            }

        if "-user" in options:
            users = {
                int(user_id)
                for user_id in await db.get_users()
                if int(user_id) > 0
            }
    except Exception as exc:
        return await sent.edit_text(
            f"Could not load broadcast targets: {type(exc).__name__}"
        )

    chats = sorted(groups | users)
    if not chats:
        return await sent.edit_text(message.lang["gcast_end"].format(0, 0))

    success_groups = 0
    success_users = 0
    failures = []

    async with broadcasting:
        for chat_id in chats:
            delivered = False
            last_error = "Delivery failed"

            # Respect Telegram's server-provided FloodWait and retry the
            # same destination instead of giving up after a few short tries.
            for attempt in range(8):
                try:
                    if copy_message:
                        await message.reply_to_message.copy(
                            chat_id=chat_id,
                            reply_markup=message.reply_to_message.reply_markup,
                        )
                    else:
                        await message.reply_to_message.forward(chat_id=chat_id)

                    if chat_id < 0:
                        success_groups += 1
                    else:
                        success_users += 1
                    delivered = True
                    break

                except errors.FloodWait as wait:
                    last_error = f"FloodWait {wait.value}s"
                    await asyncio.sleep(max(int(wait.value), 1) + 1)

                except (errors.PeerIdInvalid, errors.UserIsBlocked, errors.ChatWriteForbidden) as exc:
                    last_error = type(exc).__name__
                    break

                except Exception as exc:
                    last_error = f"{type(exc).__name__}: {exc}"
                    break

            if not delivered:
                failures.append(f"{chat_id} - {last_error}")

            # Slow, steady sending helps avoid repeated global FloodWaits.
            await asyncio.sleep(1.2)

    result_text = message.lang["gcast_end"].format(success_groups, success_users)
    if failures:
        report = BytesIO("\n".join(failures).encode("utf-8"))
        report.name = "broadcast_errors.txt"
        try:
            await message.reply_document(document=report, caption=result_text)
        except Exception:
            await sent.edit_text(
                result_text + f"\nFailed targets: {len(failures)}"
            )

    try:
        await sent.edit_text(result_text)
    except Exception:
        pass
