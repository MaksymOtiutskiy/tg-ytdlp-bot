"""
Videos the bot already has are reposted from its log channels. A plain forward shows "Forwarded from
<log channel>" in the chat; a copy looks like the bot sent the file itself. Forwards *into* the log channels
(from users) keep their header, the logs need it.
"""

import functools

from pyrogram import Client


@functools.lru_cache(maxsize=1)
def _log_channels() -> frozenset:
    from CONFIG.config import Config
    ids = set()
    for name in dir(Config):
        if "LOG" not in name.upper():
            continue
        value = getattr(Config, name, None)
        for item in (value if isinstance(value, (list, tuple, set)) else [value]):
            try:
                number = int(item)
            except (TypeError, ValueError):
                continue
            if number < -1000000000000:
                ids.add(number)
    return frozenset(ids)


_original = Client.forward_messages


def _forward_messages(self, chat_id, from_chat_id, message_ids, *args, **kwargs):
    try:
        channels = _log_channels()
        if "send_copy" not in kwargs and int(from_chat_id) in channels and int(chat_id) not in channels:
            kwargs["send_copy"] = True
    except (TypeError, ValueError):
        pass
    return _original(self, chat_id, from_chat_id, message_ids, *args, **kwargs)


def install():
    if Client.forward_messages is not _forward_messages:
        Client.forward_messages = _forward_messages
