# Version 4.0.0 # split monolith code into multiple modules
###########################################################
#        GLOBAL IMPORTS
###########################################################

# GLOBAL PATCH TO PREVENT: 'name messages is not defined'
try:
    from PATCH.GLOBAL_MESSAGES_PATCH import apply_global_messages_patch
    apply_global_messages_patch()
except Exception as e:
    print(f"⚠️  Global messages patch failed: {e}")
    # Minimal protection is already built into safe_get_messages

# NONE PATCH DISABLED - THE BUG IS ALREADY FIXED IN CODE
# try:
#     from PATCH.FIX_NONE_COMPARISONS_PATCH import apply_patch
#     apply_patch()
# except Exception as e:
#     print(f"⚠️  None comparisons patch failed: {e}")

# DEBUG PATCHES DISABLED - THE NONE BUG IS FIXED
# try:
#     from PATCH.DEBUG_NONE_COMPARISON import apply_debug_none_comparison
#     apply_debug_none_comparison()
# except Exception as e:
#     print(f"⚠️  Debug None comparison failed: {e}")
import glob
try:
    from sdnotify import SystemdNotifier  # optional, used for watchdog
except Exception:
    SystemdNotifier = None
from datetime import datetime, timedelta
import hashlib
import io
import json
import logging
import math
import os
import re
import requests
import shutil
import subprocess
import random
import sys
import threading
import time
import signal
import atexit
from datetime import datetime
from PIL import Image
from types import SimpleNamespace
from typing import Tuple
from urllib.parse import urlparse, parse_qs, urlunparse, unquote, urlencode
import traceback
# removed pyrebase (migrated to firebase_admin)
import tldextract
from pyrogram import Client, filters, idle
from pyrogram import enums
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import FloodWait
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup
)
from yt_dlp import YoutubeDL
import yt_dlp

# Config is now imported from CONFIG.config

import chardet
###########################################################
#        MODULE IMPORTS
###########################################################
# CONFIG
from CONFIG.config import Config
from HELPERS import forward_patch
forward_patch.install()  # cached videos arrive as copies, without "Forwarded from"
from CONFIG.messages import Messages, safe_get_messages
# from test_config import Config

# HELPERS (only those without handlers)
from HELPERS.app_instance import set_app
from HELPERS.download_status import *
from HELPERS.channel_guard import start_channel_guard, stop_channel_guard
from HELPERS.filesystem_hlp import *
from HELPERS.limitter import *
from HELPERS.limitter import ensure_group_admin
from HELPERS.logger import *
from HELPERS.porn import *
from HELPERS.qualifier import *
from HELPERS.safe_messeger import *

###########################################################
#        APP INITIALIZATION
###########################################################
# Pyrogram App Initialization
app = Client(
    "magic",
    api_id=Config.API_ID,
    api_hash=Config.API_HASH,
    bot_token=Config.BOT_TOKEN,
    # Handle links sent while the bot was offline instead of dropping them
    skip_updates=not getattr(Config, "PROCESS_PENDING_UPDATES", True),
)

# Set global app instance BEFORE importing handlers
set_app(app)


@app.on_raw_update(group=-1000)
async def _log_incoming(client, update, users, chats):
    """One line per incoming update (type and chat only, never the text): shows the bot hears Telegram."""
    try:
        msg = getattr(update, "message", None)
        peer = getattr(msg, "peer_id", None)
        chat = getattr(peer, "channel_id", None) or getattr(peer, "chat_id", None) or getattr(peer, "user_id", None)
        logging.getLogger("HELPERS.logger").info(f"[IN] {type(update).__name__} chat={chat}")
    except Exception:
        pass
    # reactions in groups: the AI persona counts them on links it kept quiet about
    try:
        name = type(update).__name__
        if name in ("UpdateBotMessageReaction", "UpdateBotMessageReactions"):
            from pyrogram import utils as _pyro_utils
            from HELPERS.ai_buddy import observe_reaction
            chat_id = _pyro_utils.get_peer_id(update.peer)
            if name == "UpdateBotMessageReaction":
                actor = _pyro_utils.get_peer_id(update.actor) if update.actor else None
                observe_reaction(chat_id, update.msg_id, actor, added=bool(update.new_reactions))
            else:
                total = sum(getattr(r, "count", 0) for r in (update.reactions or []))
                observe_reaction(chat_id, update.msg_id, total=total)
    except Exception as e:
        logging.getLogger("HELPERS.logger").debug(f"[IN] reaction not handled: {e}")

# DATABASE (without handlers)
from DATABASE.cache_db import *
from DATABASE.download_firebase import *
from DATABASE.firebase_init import *

# URL_PARSERS (without handlers)
from URL_PARSERS.embedder import *
from URL_PARSERS.nocookie import *
from URL_PARSERS.normalizer import *
from URL_PARSERS.tags import *
from URL_PARSERS.tiktok import *
from URL_PARSERS.url_extractor import *
from URL_PARSERS.video_extractor import *
from URL_PARSERS.youtube import *

# DOWN_AND_UP (without handlers)
from DOWN_AND_UP.down_and_audio import *
from DOWN_AND_UP.down_and_up import *
from DOWN_AND_UP.ffmpeg import *
from DOWN_AND_UP.sender import *
from DOWN_AND_UP.yt_dlp_hook import *

# HELPERS (with handlers - import after app setup)
from HELPERS.caption import *

# COMMANDS (import after app setup)
from COMMANDS.admin_cmd import *
from COMMANDS.clean_cmd import *
from COMMANDS.cookies_cmd import *
from COMMANDS.format_cmd import *
from COMMANDS.link_cmd import *
from COMMANDS.mediainfo_cmd import *
from COMMANDS.other_handlers import *
from COMMANDS.proxy_cmd import *
from COMMANDS.settings_cmd import *
from COMMANDS.split_sizer import *
from COMMANDS.subtitles_cmd import *
from COMMANDS.tag_cmd import *
# Register handlers via their own modules' decorators only (avoid global catch-all)
from COMMANDS.proxy_cmd import proxy_command
from COMMANDS.cookies_cmd import download_cookie

# DOWN_AND_UP (with handlers - import after app setup)
from DOWN_AND_UP.always_ask_menu import *

# Initialize global messages instance
messages = safe_get_messages(None)

print(messages.MAGIC_ALL_MODULES_LOADED_MSG)

###########################################################
#        BOT KEYBOARD
###########################################################
# Import decorators from HELPERS
from HELPERS.decorators import reply_with_keyboard, get_main_reply_keyboard, send_reply_keyboard_always

###########################################################
#        GROUP HANDLERS FOR ALLOWED GROUPS
###########################################################
from COMMANDS.image_cmd import image_command
from COMMANDS.mediainfo_cmd import mediainfo_command
from COMMANDS.nsfw_cmd import nsfw_command
from COMMANDS.settings_cmd import settings_command
from COMMANDS.format_cmd import set_format
from COMMANDS.split_sizer import split_command
from COMMANDS.other_handlers import link_command_handler
from COMMANDS.other_handlers import audio_command_handler, playlist_command
from COMMANDS.tag_cmd import tags_command
from URL_PARSERS.url_extractor import url_distractor
from COMMANDS.subtitles_cmd import subs_command
from COMMANDS import args_cmd
from COMMANDS.list_cmd import list_command
from COMMANDS.cookies_cmd import cookies_from_browser

def _wrap_group(fn):
    def _inner(app, message):
        if not ensure_group_admin(app, message):
            return
        return fn(app, message)
    return _inner

# /setup: the owner's first setup in Telegram (hidden command, runs before every other handler)
from HELPERS import setup_wizard
setup_wizard.register(app)

# Register group equivalents where applicable. Always registered and checked against the live list,
# so a group added later with /setup works without a restart.
def _is_allowed_group(message):
    try:
        gid = int(getattr(message.chat, 'id', 0))
        return gid in (getattr(Config, 'ALLOWED_GROUP', None) or [])
    except Exception:
        return False


def _settings_guard(fn):
    """GROUP_SETTINGS_BY=admins (chosen in /setup): only admins change the bot's settings in a group."""
    def _inner(a, m):
        from HELPERS.group_helpers import may_change_settings
        if not may_change_settings(a, m):
            safe_send_message(m.chat.id, safe_get_messages(m.chat.id).GROUP_SETTINGS_ADMINS_ONLY_MSG, message=m)
            return None
        return fn(a, m)
    return _inner


if True:
    app.on_message(filters.group & filters.command("img"))(_wrap_group(lambda a, m: image_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("mediainfo"))(_wrap_group(lambda a, m: mediainfo_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("nsfw"))(_wrap_group(lambda a, m: _settings_guard(nsfw_command)(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("proxy"))(_wrap_group(lambda a, m: proxy_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("settings"))(_wrap_group(lambda a, m: settings_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("format"))(_wrap_group(lambda a, m: set_format(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("split"))(_wrap_group(lambda a, m: split_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("link"))(_wrap_group(lambda a, m: link_command_handler(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("tags"))(_wrap_group(lambda a, m: tags_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("audio"))(_wrap_group(lambda a, m: audio_command_handler(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("playlist"))(_wrap_group(lambda a, m: playlist_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("subs"))(_wrap_group(lambda a, m: subs_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("args"))(_wrap_group(lambda a, m: args_cmd.args_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("list"))(_wrap_group(lambda a, m: list_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command("cookies_from_browser"))(_wrap_group(lambda a, m: cookies_from_browser(a, m) if _is_allowed_group(m) else None))
    # /catchup [N]: re-check recent messages for links the bot missed (admins only)
    from COMMANDS.catchup_cmd import catchup_command, stop_command
    app.on_message(filters.group & filters.command("catchup"))(_wrap_group(lambda a, m: catchup_command(a, m) if _is_allowed_group(m) else None))
    # /stop: stop queued downloads (catch-up, downloads the AI started)
    app.on_message(filters.group & filters.command("stop"), group=-1)(_wrap_group(lambda a, m: stop_command(a, m) if _is_allowed_group(m) else None))
    # /pause [30|2h|1d] and /resume: stop / restart downloading links in the group ("smoke break")
    from HELPERS.group_helpers import pause_command
    # /menu: the bot's own settings with buttons
    from COMMANDS.menu_cmd import menu_command, menu_callback
    # handler group -1: before the catch-all private text handler (url_distractor)
    app.on_message(filters.group & filters.command("menu"), group=-1)(_wrap_group(lambda a, m: menu_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.private & filters.command("menu"), group=-1)(menu_command)
    # /recipes: what the AI agent learned (owner and admins)
    from HELPERS.agent import recipes_command
    app.on_message(filters.group & filters.command("recipes"), group=-1)(_wrap_group(lambda a, m: recipes_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.private & filters.command("recipes"), group=-1)(recipes_command)
    app.on_callback_query(filters.regex(r"^dm\|"), group=-1)(menu_callback)
    # /links on|off: download links in the group or only chat
    from HELPERS.group_helpers import links_command
    app.on_message(filters.group & filters.command("links"))(_wrap_group(lambda a, m: links_command(a, m) if _is_allowed_group(m) else None))
    app.on_message(filters.group & filters.command(["pause", "resume"]))(_wrap_group(lambda a, m: _settings_guard(pause_command)(a, m) if _is_allowed_group(m) else None))

    # Text/url handler in allowed groups (topic-aware)
    # Text/url handler in allowed groups (topic-aware) including mentions
    def _guarded_text(a, m):
        if _is_allowed_group(m):
            # AI buddy: remember the message for context and chat when addressed
            try:
                from HELPERS.ai_buddy import observe_group_message
                observe_group_message(a, m)
            except Exception as _ai_e:
                from HELPERS.logger import logger as _ai_logger
                _ai_logger.warning(f"[AI] observe failed: {_ai_e}")
            return url_distractor(a, m)
        # If not allowed, do nothing (deny service silently)
        return None
    app.on_message(filters.group & filters.text)(_wrap_group(_guarded_text))

    # AI buddy / voice: observe photos, videos, stickers, GIFs and voice messages in a separate handler group,
    # so they never take updates away from the downloader handlers above
    def _ai_media(a, m):
        if not _is_allowed_group(m):
            return
        try:
            if getattr(m, "voice", None) or getattr(m, "video_note", None):
                from HELPERS.voice_stt import handle_voice
                handle_voice(a, m)
            else:
                from HELPERS.ai_buddy import observe_media
                observe_media(a, m)
        except Exception as _media_e:
            from HELPERS.logger import logger as _media_logger
            _media_logger.warning(f"[AI] media observe failed: {_media_e}")
    app.on_message(filters.group & (filters.sticker | filters.animation | filters.voice | filters.video_note | filters.photo | filters.video), group=7)(_ai_media)


    # Map basic commands to url_distractor to mimic private behavior
    for _cmd in ("start", "help", "keyboard", "clean", "search", "usage", "check_cookie", "save_as_cookie"):
        app.on_message(filters.group & filters.command(_cmd))(_wrap_group(lambda a, m, __c=_cmd: url_distractor(a, m) if _is_allowed_group(m) else None))

# Voice messages and circles in private chats with the AI persona: transcribed and answered like text
def _private_voice(a, m):
    try:
        from HELPERS.ai_buddy import _private_allowed
        user = getattr(m, "from_user", None)
        if user is not None and _private_allowed(user.id):
            from HELPERS.voice_stt import handle_voice
            handle_voice(a, m)
    except Exception as _voice_e:
        from HELPERS.logger import logger as _voice_logger
        _voice_logger.warning(f"[AI] private voice failed: {_voice_e}")
app.on_message(filters.private & (filters.voice | filters.video_note), group=7)(_private_voice)


# Photos, stickers and GIFs in private chats with the AI persona: looked at and answered
def _private_picture(a, m):
    try:
        from HELPERS.ai_buddy import observe_private_media
        observe_private_media(a, m)
    except Exception as _pic_e:
        from HELPERS.logger import logger as _pic_logger
        _pic_logger.warning(f"[AI] private picture failed: {_pic_e}")
app.on_message(filters.private & (filters.photo | filters.sticker | filters.animation), group=7)(_private_picture)

###########################################################
#        /vid command (private and groups)
###########################################################
def _vid_handler(app, message):
    messages = safe_get_messages(message.chat.id)
    # Transform "/vid [url]" into plain URL text for url_distractor
    try:
        txt = (message.text or "").strip()
        parts = txt.split()
        url = ""
        # Support syntax: /vid 1-10 https://...  -> append *1*10 to URL (supports negative indices)
        # If the first number is negative, add a minus to the second too: /vid -1-7 URL -> URL*-1*-7
        if len(parts) >= 3 and re.match(r"^-?\d+-\d*$", parts[1]):
            rng = parts[1]
            url = " ".join(parts[2:])
            # Parse range: if it starts with '-', treat both numbers as negative
            if rng.startswith("-"):
                # Format: -1-7 -> *-1*-7
                # Find the second number after the first minus
                match = re.match(r"^-(\d+)-(\d*)$", rng)
                if match:
                    first_num = f"-{match.group(1)}"
                    second_num = f"-{match.group(2)}" if match.group(2) else None
                    if url:
                        if second_num:
                            url = f"{url}*{first_num}*{second_num}"
                        else:
                            url = f"{url}*{first_num}*"
                else:
                    # Fallback: generic parsing
                    a, b = rng.split("-", 1)
                    if b != "":
                        b = f"-{b}"
                    if url:
                        url = f"{url}*{a}*{b}" if b else f"{url}*{a}*"
            else:
                # Regular format: 1-7 -> *1*7
                a, b = rng.split("-", 1)
                b = b if b != "" else None
                if url:
                    url = f"{url}*{a}*{b}" if b is not None else f"{url}*{a}*"
            if url:
                logger.info(f"🔍 [DEBUG] Converted /vid command: '{message.text}' -> '{url}'")
        else:
            # Fallback: /vid URL
            url = parts[1] if len(parts) > 1 else ""
        # Remove @bot mention if present in command
        if url.startswith("@"):  # case of "/vid @bot url"
            url = " ".join(url.split()[1:])
        if url:
            # Reuse original message for thread/reply context
            message.text = url
            return url_distractor(app, message)
        else:
            from HELPERS.safe_messeger import safe_send_message
            from pyrogram import enums
            from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            kb = InlineKeyboardMarkup([[InlineKeyboardButton(messages.URL_EXTRACTOR_VID_HELP_CLOSE_BUTTON_MSG, callback_data="vid_help|close")]])
            help_text = (
                messages.MAGIC_VID_HELP_TITLE_MSG +
                messages.MAGIC_VID_HELP_USAGE_MSG +
                messages.MAGIC_VID_HELP_EXAMPLES_MSG +
                messages.MAGIC_VID_HELP_EXAMPLE_1_MSG +
                messages.MAGIC_VID_HELP_EXAMPLE_2_MSG +
                messages.MAGIC_VID_HELP_EXAMPLE_3_MSG +
                messages.MAGIC_VID_HELP_ALSO_SEE_MSG
            )
            safe_send_message(message.chat.id, help_text, parse_mode=enums.ParseMode.HTML, reply_markup=kb, message=message)
    except Exception:
        from HELPERS.safe_messeger import safe_send_message
        from pyrogram import enums
        from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(messages.URL_EXTRACTOR_VID_HELP_CLOSE_BUTTON_MSG, callback_data="vid_help|close")]])
        help_text = (
            messages.MAGIC_VID_HELP_TITLE_MSG +
            messages.MAGIC_VID_HELP_USAGE_MSG +
            messages.MAGIC_VID_HELP_EXAMPLES_MSG +
            messages.MAGIC_VID_HELP_EXAMPLE_1_MSG +
            messages.MAGIC_VID_HELP_EXAMPLE_2_MSG +
            messages.MAGIC_VID_HELP_EXAMPLE_3_MSG +
            messages.MAGIC_VID_HELP_ALSO_SEE_MSG
        )
        safe_send_message(message.chat.id, help_text, parse_mode=enums.ParseMode.HTML, reply_markup=kb, message=message)

# Register /vid in private and allowed groups
app.on_message(filters.command("vid") & filters.private)(_vid_handler)
if True:
    app.on_message(filters.group & filters.command("vid"))(_wrap_group(lambda a, m: _vid_handler(a, m) if _is_allowed_group(m) else None))

# Help close handler for /vid
@app.on_callback_query(filters.regex(r"^vid_help\|"))
def vid_help_callback(app, callback_query):
    messages = safe_get_messages(None)
    data = callback_query.data.split("|")[1]
    if data == "close":
        try:
            callback_query.message.delete()
        except Exception:
            try:
                callback_query.edit_message_reply_markup(reply_markup=None)
            except Exception:
                pass
        try:
            callback_query.answer(messages.MAGIC_HELP_CLOSED_MSG)
        except Exception:
            pass
        return

###########################################################
#        APP STARTS
###########################################################
# ###############################################################################################
# Global starting point list (do not modify)
starting_point = []

# ###############################################################################################

# Run the automatic loading of the Firebase cache (only if Firebase is enabled)
use_firebase = getattr(Config, 'USE_FIREBASE', True)
if use_firebase:
    start_auto_cache_reloader()
else:
    print("ℹ️ Automatic cache reload is disabled (local mode)")

def cleanup_on_exit():
    messages = safe_get_messages(None)
    """Cleanup function to close Firebase connections, HTTP sessions and logger on exit"""
    try:
        # Close all HTTP sessions first
        try:
            from HELPERS.http_manager import close_all_sessions
            close_all_sessions()
            print("✅ HTTP sessions closed")
        except Exception as e:
            print(f"⚠️ Error closing HTTP sessions: {e}")
        
        # Save settings and video cache to MongoDB before the container goes away
        try:
            from HELPERS.state_store import sync as _state_sync
            _state_sync()
        except Exception as e:
            print(f"⚠️ Error saving state: {e}")

        # Close Firebase connections
        from DATABASE.cache_db import close_all_firebase_connections
        close_all_firebase_connections()
        
        # Close logger handlers
        try:
            from HELPERS.logger import close_logger
            close_logger()
        except Exception as e:
            print(messages.MAGIC_ERROR_CLOSING_LOGGER_MSG.format(error=e))
        
        print(messages.MAGIC_CLEANUP_COMPLETED_MSG)
    except Exception as e:
        print(messages.MAGIC_ERROR_DURING_CLEANUP_MSG.format(error=e))

# Register cleanup function
atexit.register(cleanup_on_exit)

# Register signal handlers for graceful shutdown
def signal_handler(sig, frame):
    messages = safe_get_messages(None)
    """Handle shutdown signals gracefully"""
    print(messages.MAGIC_SIGNAL_RECEIVED_MSG.format(signal=sig))
    cleanup_on_exit()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

def _start_updates_keepalive(client):
    """After a reconnect Telegram stops pushing updates to a session until it sends a request.
    A cheap updates.getState every minute keeps the bot from going silent."""
    import asyncio
    from pyrogram.raw import functions

    async def _loop():
        while True:
            await asyncio.sleep(60)
            try:
                await client.invoke(functions.updates.GetState())
            except Exception as e:
                logger.warning(f"[KEEPALIVE] getState failed: {e}")

    return client.loop.create_task(_loop())


def _become_leader_state():
    """Failover: fresh settings and video cache from the database before taking over."""
    from HELPERS import state_store
    state_store.set_writer(True)
    try:
        from HELPERS import bot_settings
        bot_settings.reload_from_db()
    except Exception as e:
        print(f"⚠️ /setup settings reload failed: {e}")
    if state_store.restore():
        try:
            from DATABASE.cache_db import load_firebase_cache
            load_firebase_cache()
        except Exception as e:
            print(f"⚠️ Cache reload after takeover failed: {e}")


if __name__ == "__main__":
    from HELPERS import leader, state_store
    try:
        state_store.start_sync_loop()
    except Exception as e:
        print(f"⚠️ State sync not started: {e}")
    try:  # which YouTube client works from this address without cookies
        from HELPERS import yt_probe
        yt_probe.start()
    except Exception as e:
        print(f"⚠️ YouTube probe not started: {e}")
    try:  # leftovers of AI agent jobs
        from HELPERS import agent
        agent.cleanup_workspace()
    except Exception as e:
        print(f"⚠️ Agent cleanup failed: {e}")
    try:  # the AI client library of the chosen provider, installed now instead of at the first message
        from HELPERS import ai_client, lazy_pip
        if ai_client.configured():
            from HELPERS import persona_store, voice_out
            lazy_pip.prefetch("anthropic" if ai_client.provider() == "anthropic" else "openai",
                              "edge_tts" if voice_out.enabled() else None,
                              "google.auth" if persona_store._doc_id() and persona_store._service_account_info() else None)
    except Exception as e:
        print(f"⚠️ AI library check failed: {e}")

    from HELPERS import presence
    setup_wizard.announce_claim_code()

    def _after_connect():
        """Things that need the connection: offer the setup to a new owner, the command hints."""
        try:
            setup_wizard.apply_commands(app)
            setup_wizard.offer_on_start(app)
        except Exception as e:
            print(f"⚠️ Setup offer failed: {e}")

    if not leader.enabled():
        app.start()
        presence.online(app)
        _after_connect()
        start_channel_guard(app)
        _start_updates_keepalive(app)
        idle()
        presence.resting(app)
        try:
            app.loop.run_until_complete(stop_channel_guard())
        except Exception:
            pass
        app.stop()
    else:
        # Failover mode (BOT_ROLE=primary|standby): connect to Telegram only while holding the lease
        # A deliberate stop (Ctrl+C, SIGTERM from the host) shows "resting"; losing the lease to the
        # standby does not (the standby sets its own status when it connects).
        try:
            while True:
                state_store.set_writer(False)
                leader.wait_until_leader()
                _become_leader_state()
                app.start()
                presence.online(app, standby=leader.role() == "standby")
                _after_connect()
                start_channel_guard(app)
                keepalive = _start_updates_keepalive(app)
                print(f"✅ Running as {leader.role()} leader ({leader.INSTANCE})")
                # Keep the event loop running (it handles the updates) while the lease is checked in a thread
                import asyncio
                app.loop.run_until_complete(asyncio.to_thread(leader.wait_until_lost))
                keepalive.cancel()
                state_store.sync()
                state_store.set_writer(False)
                try:
                    app.loop.run_until_complete(stop_channel_guard())
                except Exception:
                    pass
                # pyrogram's stop() clears every registered handler; put them back for the next start
                handlers = [(g, list(hs)) for g, hs in sorted(app.dispatcher.groups.items())]
                app.stop()
                for g, hs in handlers:
                    app.dispatcher.groups[g] = hs
                leader.release()
                print("⏸ Handed over, back to standby")
        except (KeyboardInterrupt, SystemExit):
            try:
                if app.is_connected:
                    presence.resting(app)
            except Exception as e:
                print(f"⚠️ Resting status not set: {e}")
            raise
