# Decorators for automatic app usage
from functools import wraps
import os
# ####################################################################################
# Decorators for bot functionality
# ####################################################################################

from HELPERS.app_instance import get_app
from HELPERS.logger import logger
from CONFIG.config import Config
from HELPERS.safe_messeger import safe_send_message
from CONFIG.messages import Messages, safe_get_messages

def app_handler(func):
    """Decorator to automatically inject app instance"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        # If first argument is not app, inject it
        if args and hasattr(args[0], 'send_message'):
            # First argument is already app
            return func(*args, **kwargs)
        else:
            # Inject app as first argument
            app = get_app()
            return func(app, *args, **kwargs)
    return wrapper
# Get app instance
app = get_app()

# eternal reply-keyboard and reliable work with files
reply_keyboard_msg_ids = {}  # user_id: message_id

def get_main_reply_keyboard(mode="2x3"):
    messages = safe_get_messages(None)
    """Function for permanent reply-keyboard"""
    from pyrogram.types import ReplyKeyboardMarkup
    
    if mode == "1x3":
        keyboard = [
            ["/clean", "/cookie", "/settings"]
        ]
    elif mode == "FULL":
        keyboard = [
            [messages.CLEAN_EMOJI, messages.COOKIE_EMOJI, messages.SETTINGS_EMOJI, messages.PROXY_EMOJI, messages.IMAGE_EMOJI, messages.SEARCH_EMOJI, messages.ARGS_EMOJI],
            [messages.VIDEO_EMOJI, messages.USAGE_EMOJI, messages.SPLIT_EMOJI, messages.AUDIO_EMOJI, messages.SUBTITLE_EMOJI, messages.LANGUAGE_EMOJI, messages.NSFW_EMOJI],
            [messages.TAG_EMOJI, messages.HELP_EMOJI, messages.LIST_EMOJI, messages.PLAY_EMOJI, messages.KEYBOARD_EMOJI, messages.LINK_EMOJI, "🧾"]
        ]
    else:  # 2x3 mode (default)
        keyboard = [
            ["/clean", "/cookie", "/settings"],
            ["/playlist", "/search", "/help"]
        ]
    
    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True,
        one_time_keyboard=False
    )

def send_reply_keyboard_always(user_id, mode="2x3"):
    """Send persistent reply keyboard to user"""
    global reply_keyboard_msg_ids
    try:
        msg_id = reply_keyboard_msg_ids.get(user_id)
        if msg_id:
            try:
                app.edit_message_text(user_id, msg_id, "\u2063", reply_markup=get_main_reply_keyboard(mode))
                return
            except Exception as e:
                # Log only if the error is not MESSAGE_ID_INVALID
                if 'MESSAGE_ID_INVALID' not in str(e):
                    logger.warning(f"Failed to edit persistent reply keyboard: {e}")
                # If it didn't work, we delete the id to avoid getting stuck
                reply_keyboard_msg_ids.pop(user_id, None)
        # Always after failure or if there is no id - send a new one
        msg = safe_send_message(user_id, "\u2063", reply_markup=get_main_reply_keyboard(mode))
        # If sending failed (e.g., FloodWait), don't try to access msg.id
        if not msg or not hasattr(msg, "id"):
            return
        # If there was another service msg_id (and it is not equal to the new one), we try to delete the old message
        if msg_id and msg_id != msg.id:
            try:
                app.delete_messages(user_id, [msg_id])
            except Exception as e:
                logger.warning(f"Failed to delete old reply keyboard message: {e}")
        reply_keyboard_msg_ids[user_id] = msg.id
    except Exception as e:
        logger.warning(f"Failed to send persistent reply keyboard: {e}")

# A reply keyboard stays in the user's Telegram once sent, so it is sent once per mode instead of
# after every message (each resend was a new blank message, as Telegram cannot add it by editing).
_KEYBOARD_SENT_FILE = "keyboard_sent.txt"


def _keyboard_needs_sending(user_dir, keyboard_file, mode):
    marker = os.path.join(user_dir, _KEYBOARD_SENT_FILE)
    try:
        with open(marker, "r") as f:
            if f.read().strip() != mode:
                return True
        # /keyboard changed the setting (or turned it off and on) after the last send;
        # 2 s of slack, as a restore from the database writes both files at about the same time
        if os.path.exists(keyboard_file) and os.path.getmtime(keyboard_file) > os.path.getmtime(marker) + 2:
            return True
        return False
    except OSError:
        return True


def _keyboard_was_shown(user_dir):
    """True when the last keyboard sent to this user was a visible one (or it is unknown: older versions)."""
    marker = os.path.join(user_dir, _KEYBOARD_SENT_FILE)
    try:
        with open(marker, "r") as f:
            return f.read().strip() != "OFF"
    except OSError:
        return True


def _mark_keyboard_sent(user_dir, mode):
    try:
        os.makedirs(user_dir, exist_ok=True)
        with open(os.path.join(user_dir, _KEYBOARD_SENT_FILE), "w") as f:
            f.write(mode)
    except OSError as e:
        logger.warning(f"Failed to save keyboard state: {e}")


# Remove conflicting on_message from decorators.py
# It should live only in handler_registry.py

def reply_with_keyboard(func):
    """Wrapper for any custom action that adds reply keyboard"""
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        # Determine user_id from arguments (Pyrogram message/chat)
        user_id = None
        if 'message' in kwargs:
            user_id = getattr(kwargs['message'].chat, 'id', None)
        elif len(args) > 0 and hasattr(args[0], 'chat'):
            user_id = getattr(args[0].chat, 'id', None)
        elif len(args) > 1 and hasattr(args[1], 'chat'):
            user_id = getattr(args[1].chat, 'id', None)
        
        # Never post the reply-keyboard service message in groups: it spams the chat
        try:
            if user_id and int(user_id) < 0:
                user_id = None
        except (TypeError, ValueError):
            pass

        if user_id:
            # Check if keyboard is enabled for this user
            user_dir = f'./users/{user_id}'
            keyboard_file = f'{user_dir}/keyboard.txt'
            
            # Default for users who never ran /keyboard: REPLY_KEYBOARD_DEFAULT (OFF unless set)
            default_mode = str(getattr(Config, "REPLY_KEYBOARD_DEFAULT", "OFF") or "OFF").strip().upper()
            default_mode = default_mode if default_mode in ("1X3", "2X3", "FULL") else "OFF"
            default_mode = default_mode.replace("X", "x")
            keyboard_enabled = default_mode != "OFF"
            keyboard_mode = default_mode if keyboard_enabled else "2x3"

            if os.path.exists(keyboard_file):
                try:
                    with open(keyboard_file, 'r') as f:
                        setting = f.read().strip()
                        if setting == "OFF":
                            keyboard_enabled = False
                        elif setting in ["1x3", "2x3", "FULL"]:
                            keyboard_enabled = True
                            keyboard_mode = setting
                except:
                    pass
            
            # Only show keyboard if enabled and not /keyboard command
            if keyboard_enabled:
                # Check if this is a /keyboard command (exclude only /keyboard)
                is_keyboard_command = False
                if 'message' in kwargs and hasattr(kwargs['message'], 'text'):
                    is_keyboard_command = kwargs['message'].text == "/keyboard"
                elif len(args) > 1 and hasattr(args[1], 'text'):
                    is_keyboard_command = args[1].text == "/keyboard"
                
                if not is_keyboard_command and _keyboard_needs_sending(user_dir, keyboard_file, keyboard_mode):
                    send_reply_keyboard_always(user_id, keyboard_mode)
                    _mark_keyboard_sent(user_dir, keyboard_mode)
            elif _keyboard_was_shown(user_dir) and not str(getattr(kwargs.get('message') or (args[1] if len(args) > 1 else None),
                                                                    'text', '') or '').startswith('/keyboard'):
                # Buttons are off now but the user still has them from before: hide them once
                try:
                    from pyrogram.types import ReplyKeyboardRemove
                    safe_send_message(user_id, "⌨️", reply_markup=ReplyKeyboardRemove())
                except Exception as e:
                    logger.warning(f"Failed to hide reply keyboard: {e}")
                _mark_keyboard_sent(user_dir, "OFF")

        return result

    return wrapper 


def _extract_message_arg(args, kwargs):
    """Return best-effort message-like object from handler args."""
    for obj in list(args) + list(kwargs.values()):
        if hasattr(obj, "chat"):
            return obj
        if hasattr(obj, "message") and getattr(obj, "message", None):
            return obj.message
    return None


def _format_handler_context(func_name, message_obj):
    chat = getattr(message_obj, "chat", None) if message_obj else None
    from_user = getattr(message_obj, "from_user", None) if message_obj else None
    chat_id = getattr(chat, "id", None)
    chat_type = getattr(chat, "type", None)
    from_id = getattr(from_user, "id", None)
    text = None
    for attr in ("text", "caption", "data"):
        value = getattr(message_obj, attr, None) if message_obj else None
        if value:
            text = value
            break
    if isinstance(text, str) and len(text) > 160:
        text = text[:157] + "..."
    return f"{func_name} chat={chat_id} type={chat_type} from={from_id} text={text!r}"


def background_handler(func=None, *, label=None):
    """
    Decorator that offloads a handler into a background ThreadPoolExecutor
    and logs its lifecycle so long-running jobs don't block Pyrogram updates.
    """
    if func is None:
        return lambda f: background_handler(f, label=label)

    @wraps(func)
    def wrapper(*args, **kwargs):
        message_obj = _extract_message_arg(args, kwargs)
        context = _format_handler_context(label or func.__name__, message_obj)
        logger.info(f"[INBOUND] {context}")
        try:
            logger.info(f"[HANDLER-START] {context}")
            result = func(*args, **kwargs)
            logger.info(f"[HANDLER-DONE] {context}")
            return result
        except Exception:
            logger.exception(f"[HANDLER-CRASH] {context}")
            raise

    return wrapper

    
