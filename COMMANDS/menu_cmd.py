"""
/menu: one place for the bot's own settings, with buttons.

In a group: downloads (on/off, quality, captions, sites not downloaded), the AI buddy (on/off,
chattiness, reactions and memes), the smoke break and the language. Anyone can look, admins of the
bot (OWNER_ID / ADMIN_IDS) and group administrators can change.
In private (bot admins): pick one of the bot's groups, plus private options (AI in private,
the reply keyboard).

Callback data: "dm|<chat_id>|<action>|<arg>" (Telegram limit 64 bytes).
"""

import time

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton as Btn, InlineKeyboardMarkup

from CONFIG.config import Config
from HELPERS import chat_settings
from HELPERS.logger import logger

T = {
    "uk": {
        "title": "⚙️ <b>Налаштування {name}</b>",
        "links": "🔗 Скачування", "ai": "🤖 Балачки (ШІ)", "pause": "☕ Перекур", "lang": "🌐 Мова",
        "close": "✖️ Закрити", "back": "⬅️ Назад", "private": "👤 Особисті",
        "on": "увімкнено", "off": "вимкнено",
        "s_links": "Скачування: {v}", "s_quality": "Якість: {v}", "s_sites": "Не качає з: {v}",
        "s_ai": "Балачки: {v}", "s_chat": "Балакучість: {v}", "s_memes": "Реакції, гіфки, меми: {v}",
        "s_pause": "Перекур: {v}", "s_lang": "Мова: {v}",
        "none": "—", "working": "немає", "until": "до {t}", "until_resume": "поки не покличуть",
        "t_links": "Качати посилання", "t_caption": "Короткий підпис до відео",
        "sites_hint": "Щоб не качати з якогось сайту, скажи боту словами («не качай з інсти»). Натисни на сайт, щоб знову качати.",
        "sites_hint_no_ai": "Список заповнюється, коли увімкнені балачки (ШІ): попросіть бота словами. Натисни на сайт, щоб знову качати.",
        "not_set_up": "не налаштовано",
        "ai_not_set_up": "ШІ не налаштований: додайте AI_PROVIDER, AI_API_KEY і AI_MODEL (див. docs/RENDER.md).",
        "t_ai": "Балакати в чаті", "t_memes": "Реакції, гіфки, меми",
        "quiet": "🤫 тихий", "normal": "🙂 звичайний", "chatty": "🗣 балакучий",
        "p30": "30 хв", "p60": "1 год", "p180": "3 год", "pinf": "поки не покличуть", "resume": "▶️ До роботи",
        "best": "макс",
        "pick_group": "Обери групу або особисті налаштування:",
        "t_ai_private": "ШІ в особистих", "t_keyboard": "Кнопки внизу (/clean /settings…)",
        "admins_only": "Змінювати можуть тільки адміни",
        "saved": "Збережено",
    },
    "en": {
        "title": "⚙️ <b>{name} settings</b>",
        "links": "🔗 Downloads", "ai": "🤖 Chat (AI)", "pause": "☕ Smoke break", "lang": "🌐 Language",
        "close": "✖️ Close", "back": "⬅️ Back", "private": "👤 Private",
        "on": "on", "off": "off",
        "s_links": "Downloads: {v}", "s_quality": "Quality: {v}", "s_sites": "Not downloaded from: {v}",
        "s_ai": "Chat: {v}", "s_chat": "Chattiness: {v}", "s_memes": "Reactions, GIFs, memes: {v}",
        "s_pause": "Smoke break: {v}", "s_lang": "Language: {v}",
        "none": "—", "working": "none", "until": "until {t}", "until_resume": "until called back",
        "t_links": "Download links", "t_caption": "Short video captions",
        "sites_hint": "To skip a site, just tell the bot (\"don't download from instagram\"). Tap a site to download from it again.",
        "sites_hint_no_ai": "This list is filled when the chat (AI) is on: ask the bot in words. Tap a site to download from it again.",
        "not_set_up": "not set up",
        "ai_not_set_up": "The AI is not set up: add AI_PROVIDER, AI_API_KEY and AI_MODEL (see docs/RENDER.md).",
        "t_ai": "Talk in the chat", "t_memes": "Reactions, GIFs, memes",
        "quiet": "🤫 quiet", "normal": "🙂 normal", "chatty": "🗣 chatty",
        "p30": "30 min", "p60": "1 h", "p180": "3 h", "pinf": "until called back", "resume": "▶️ Back to work",
        "best": "max",
        "pick_group": "Pick a group or the private settings:",
        "t_ai_private": "AI in private", "t_keyboard": "Bottom buttons (/clean /settings…)",
        "admins_only": "Only admins can change this",
        "saved": "Saved",
    },
    "ru": {
        "title": "⚙️ <b>Настройки {name}</b>",
        "links": "🔗 Скачивание", "ai": "🤖 Болтовня (ИИ)", "pause": "☕ Перекур", "lang": "🌐 Язык",
        "close": "✖️ Закрыть", "back": "⬅️ Назад", "private": "👤 Личные",
        "on": "включено", "off": "выключено",
        "s_links": "Скачивание: {v}", "s_quality": "Качество: {v}", "s_sites": "Не качает с: {v}",
        "s_ai": "Болтовня: {v}", "s_chat": "Болтливость: {v}", "s_memes": "Реакции, гифки, мемы: {v}",
        "s_pause": "Перекур: {v}", "s_lang": "Язык: {v}",
        "none": "—", "working": "нет", "until": "до {t}", "until_resume": "пока не позовут",
        "t_links": "Качать ссылки", "t_caption": "Короткая подпись к видео",
        "sites_hint": "Чтобы не качать с какого-то сайта, скажи боту словами («не качай с инсты»). Нажми на сайт, чтобы снова качать.",
        "sites_hint_no_ai": "Список заполняется, когда включена болтовня (ИИ): попросите бота словами. Нажми на сайт, чтобы снова качать.",
        "not_set_up": "не настроено",
        "ai_not_set_up": "ИИ не настроен: добавьте AI_PROVIDER, AI_API_KEY и AI_MODEL (см. docs/RENDER.md).",
        "t_ai": "Болтать в чате", "t_memes": "Реакции, гифки, мемы",
        "quiet": "🤫 тихий", "normal": "🙂 обычный", "chatty": "🗣 болтливый",
        "p30": "30 мин", "p60": "1 ч", "p180": "3 ч", "pinf": "пока не позовут", "resume": "▶️ За работу",
        "best": "макс",
        "pick_group": "Выбери группу или личные настройки:",
        "t_ai_private": "ИИ в личке", "t_keyboard": "Кнопки внизу (/clean /settings…)",
        "admins_only": "Менять могут только админы",
        "saved": "Сохранено",
    },
}


def _langs():
    """Every language the bot speaks, as (code, label)."""
    try:
        from CONFIG.LANGUAGES.language_router import language_router
        return tuple(language_router.get_available_languages().items())
    except Exception:
        return (("uk", "🇺🇦 Українська"), ("en", "🇬🇧 English"), ("ru", "🇷🇺 Русский"))


def _ai_ready():
    try:
        from HELPERS import ai_buddy
        return bool(ai_buddy.ai_enabled())
    except Exception:
        return False


def _ai_private_allowed(user_id):
    try:
        from HELPERS import ai_buddy
        return bool(ai_buddy.ai_enabled() and ai_buddy._private_allowed(user_id))
    except Exception:
        return False


# ------------------------------------------------------------------------------ helpers

def _lang(chat_id):
    try:
        from CONFIG.LANGUAGES.language_router import language_router
        code = language_router.get_user_language(chat_id)
    except Exception:
        code = getattr(Config, "DEFAULT_LANGUAGE", "en")
    if code in ("uk", "ua"):
        return "uk"
    return "ru" if code == "ru" else "en"


def _t(chat_id, key, **kw):
    text = T[_lang(chat_id)].get(key) or T["en"].get(key, key)
    return text.format(**kw) if kw else text


def _cb(chat_id, action, arg=""):
    return f"dm|{chat_id}|{action}|{arg}"[:64]


def _onoff(chat_id, value):
    return _t(chat_id, "on") if value else _t(chat_id, "off")


def _check(value):
    return "✅" if value else "⬜️"


def _bot_name():
    names = [n.strip() for n in str(getattr(Config, "AI_PERSONA_NAME", "") or "").split(",") if n.strip()]
    return names[0] if names else (getattr(Config, "BOT_NAME", "") or "bot")


def _is_bot_admin(user_id):
    return int(user_id) in [int(x) for x in getattr(Config, "ADMIN", []) or []]


def _can_change(app, chat_id, user_id):
    if _is_bot_admin(user_id):
        return True
    if int(chat_id) < 0:
        try:
            member = app.get_chat_member(chat_id, user_id)
            return getattr(member, "status", None) in (enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER)
        except Exception:
            return False
    return int(chat_id) == int(user_id)


def _pause_text(chat_id, ui):
    from HELPERS.group_helpers import paused_until
    until = paused_until(chat_id)
    if until is None:
        return _t(ui, "working")
    if not until:
        return _t(ui, "until_resume")
    return _t(ui, "until", t=time.strftime("%H:%M", time.localtime(until)))


# ------------------------------------------------------------------------------ screens
# `chat` is the chat being configured, `ui` the chat the menu is shown in (its language)

def _screen_main(chat, ui):
    st = chat_settings.all_settings(chat)
    quality = _t(ui, "best") if st["quality"] == "best" else st["quality"] + "p"
    lang_code = dict(_langs()).get(_lang_code(chat), _lang_code(chat))
    ai_ready = _ai_ready()
    if ai_ready:
        ai_line = _t(ui, "s_ai", v=_onoff(ui, st["ai"])) + (f" · {_t(ui, 's_chat', v=_t(ui, st['chattiness']))}" if st["ai"] else "")
    else:
        ai_line = _t(ui, "s_ai", v=_t(ui, "not_set_up"))
    lines = [
        _t(ui, "title", name=_bot_name()), "",
        _t(ui, "s_links", v=_onoff(ui, st["links"])) + (f" · {_t(ui, 's_quality', v=quality)}" if st["links"] else ""),
        _t(ui, "s_sites", v=", ".join(st["skip_sites"]) or _t(ui, "none")),
        ai_line,
    ] + ([_t(ui, "s_memes", v=_onoff(ui, st["memes"]))] if ai_ready else []) + [
        _t(ui, "s_pause", v=_pause_text(chat, ui)),
        _t(ui, "s_lang", v=lang_code),
    ]
    rows = [
        [Btn(_t(ui, "links"), callback_data=_cb(chat, "links")), Btn(_t(ui, "ai"), callback_data=_cb(chat, "ai"))],
        [Btn(_t(ui, "pause"), callback_data=_cb(chat, "pause")), Btn(_t(ui, "lang"), callback_data=_cb(chat, "lang"))],
    ]
    rows.append([Btn(_t(ui, "back"), callback_data=_cb(0, "home"))] if ui > 0 else [])
    rows[-1].append(Btn(_t(ui, "close"), callback_data=_cb(chat, "close")))
    return "\n".join(lines), InlineKeyboardMarkup(rows)


def _screen_links(chat, ui):
    st = chat_settings.all_settings(chat)
    rows = [[Btn(f"{_check(st['links'])} {_t(ui, 't_links')}", callback_data=_cb(chat, "set", "links"))]]
    rows.append([Btn(("• " if st["quality"] == q else "") + (_t(ui, "best") if q == "best" else q + "p"),
                     callback_data=_cb(chat, "quality", q)) for q in chat_settings.QUALITIES])
    rows.append([Btn(f"{_check(st['compact_caption'])} {_t(ui, 't_caption')}", callback_data=_cb(chat, "set", "compact_caption"))])
    for site in st["skip_sites"][:8]:
        rows.append([Btn(f"🚫 {site} ✖️", callback_data=_cb(chat, "allow", site[:30]))])
    rows.append([Btn(_t(ui, "back"), callback_data=_cb(chat, "main"))])
    hint = "sites_hint" if (_ai_ready() and st["ai"]) else "sites_hint_no_ai"
    text = f"{_t(ui, 'links')}\n\n{_t(ui, hint)}"
    return text, InlineKeyboardMarkup(rows)


def _screen_ai(chat, ui):
    if not _ai_ready():
        rows = [[Btn(_t(ui, "back"), callback_data=_cb(chat, "main"))]]
        return f"{_t(ui, 'ai')}\n\n{_t(ui, 'ai_not_set_up')}", InlineKeyboardMarkup(rows)
    st = chat_settings.all_settings(chat)
    rows = [
        [Btn(f"{_check(st['ai'])} {_t(ui, 't_ai')}", callback_data=_cb(chat, "set", "ai"))],
        [Btn(("• " if st["chattiness"] == c else "") + _t(ui, c), callback_data=_cb(chat, "chat", c))
         for c in ("quiet", "normal", "chatty")],
        [Btn(f"{_check(st['memes'])} {_t(ui, 't_memes')}", callback_data=_cb(chat, "set", "memes"))],
        [Btn(_t(ui, "back"), callback_data=_cb(chat, "main"))],
    ]
    return _t(ui, "ai"), InlineKeyboardMarkup(rows)


def _screen_pause(chat, ui):
    rows = [
        [Btn(_t(ui, "p30"), callback_data=_cb(chat, "p", "30")), Btn(_t(ui, "p60"), callback_data=_cb(chat, "p", "60")),
         Btn(_t(ui, "p180"), callback_data=_cb(chat, "p", "180"))],
        [Btn(_t(ui, "pinf"), callback_data=_cb(chat, "p", "0")), Btn(_t(ui, "resume"), callback_data=_cb(chat, "p", "resume"))],
        [Btn(_t(ui, "back"), callback_data=_cb(chat, "main"))],
    ]
    return f"{_t(ui, 'pause')}: {_pause_text(chat, ui)}", InlineKeyboardMarkup(rows)


def _lang_code(chat):
    try:
        from CONFIG.LANGUAGES.language_router import language_router
        return language_router.get_user_language(chat)
    except Exception:
        return "en"


def _screen_lang(chat, ui):
    current = _lang_code(chat)
    rows = [[Btn(("• " if current == code else "") + label, callback_data=_cb(chat, "setlang", code))] for code, label in _langs()]
    rows.append([Btn(_t(ui, "back"), callback_data=_cb(chat, "main"))])
    return _t(ui, "lang"), InlineKeyboardMarkup(rows)


def _screen_home(app, user_id):
    """Private menu: the bot's groups and the private options."""
    rows = []
    for gid in getattr(Config, "ALLOWED_GROUP", []) or []:
        title = str(gid)
        try:
            title = app.get_chat(gid).title or title
        except Exception:
            pass
        rows.append([Btn(f"👥 {title}", callback_data=_cb(gid, "main"))])
    rows.append([Btn(_t(user_id, "private"), callback_data=_cb(user_id, "priv"))])
    rows.append([Btn(_t(user_id, "close"), callback_data=_cb(user_id, "close"))])
    return f"{_t(user_id, 'title', name=_bot_name())}\n\n{_t(user_id, 'pick_group')}", InlineKeyboardMarkup(rows)


def _keyboard_on(user_id):
    import os
    try:
        with open(os.path.join("users", str(user_id), "keyboard.txt")) as f:
            return f.read().strip().upper() not in ("", "OFF")
    except OSError:
        return str(getattr(Config, "REPLY_KEYBOARD_DEFAULT", "OFF")).upper() != "OFF"


def _screen_private(user_id):
    rows = []
    if _ai_private_allowed(user_id):
        ai_private = chat_settings.get(user_id, "ai")
        rows.append([Btn(f"{_check(ai_private)} {_t(user_id, 't_ai_private')}", callback_data=_cb(user_id, "set", "ai"))])
    rows.append([Btn(f"{_check(_keyboard_on(user_id))} {_t(user_id, 't_keyboard')}", callback_data=_cb(user_id, "kbd"))])
    # Only bot admins get the list of the bot's groups behind "Back"
    if _is_bot_admin(user_id):
        rows.append([Btn(_t(user_id, "back"), callback_data=_cb(0, "home"))])
    else:
        rows.append([Btn(_t(user_id, "close"), callback_data=_cb(user_id, "close"))])
    return _t(user_id, "private"), InlineKeyboardMarkup(rows)


def _render(app, chat, ui, screen, user_id):
    if screen == "home":
        if not _is_bot_admin(user_id):
            return _screen_private(user_id)
        return _screen_home(app, user_id)
    if screen == "priv":
        return _screen_private(user_id)
    return {"links": _screen_links, "ai": _screen_ai, "pause": _screen_pause, "lang": _screen_lang}.get(
        screen, _screen_main)(chat, ui)


# ------------------------------------------------------------------------------ handlers

def menu_command(app, message):
    chat_id = message.chat.id
    user = getattr(message, "from_user", None)
    if chat_id > 0:
        if user is None or not _is_bot_admin(user.id):
            text, markup = _screen_private(chat_id)
        else:
            text, markup = _screen_home(app, chat_id)
    else:
        text, markup = _screen_main(chat_id, chat_id)
    try:
        app.send_message(chat_id, text, reply_markup=markup, parse_mode=enums.ParseMode.HTML,
                         message_thread_id=getattr(message, "message_thread_id", None))
    except Exception as e:
        logger.warning(f"[MENU] send failed: {e}")


def menu_callback(app, callback_query):
    try:
        _, chat_s, action, arg = (callback_query.data.split("|", 3) + ["", "", ""])[:4]
        chat = int(chat_s)
    except Exception:
        return callback_query.answer()
    ui = callback_query.message.chat.id
    user_id = callback_query.from_user.id
    if action == "home":
        chat = ui
    # Settings of a group from a private chat: bot admins only
    if ui > 0 and chat < 0 and not _is_bot_admin(user_id):
        return callback_query.answer(_t(ui, "admins_only"), show_alert=True)

    if action == "close":
        try:
            callback_query.message.delete()
        except Exception:
            pass
        return callback_query.answer()

    screen = action
    changes = {"set", "quality", "allow", "chat", "p", "setlang", "kbd"}
    if action in changes:
        if not _can_change(app, chat, user_id):
            return callback_query.answer(_t(ui, "admins_only"), show_alert=True)
        screen = _apply(app, chat, action, arg)

    text, markup = _render(app, chat, ui, screen, user_id)
    try:
        callback_query.edit_message_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
    except Exception as e:
        if "MESSAGE_NOT_MODIFIED" not in str(e):
            logger.warning(f"[MENU] edit failed: {e}")
    callback_query.answer(_t(ui, "saved") if action in changes else None)


def _apply(app, chat, action, arg):
    """Change a setting; returns the screen to show next."""
    if action == "set" and arg in ("links", "compact_caption", "ai", "memes"):
        chat_settings.set(chat, arg, not chat_settings.get(chat, arg))
        return "priv" if chat > 0 else ("ai" if arg in ("ai", "memes") else "links")
    if action == "quality" and arg in chat_settings.QUALITIES:
        chat_settings.set(chat, "quality", arg)
        return "links"
    if action == "allow":
        sites = chat_settings.get(chat, "skip_sites") or []
        site = next((s for s in sites if s.startswith(arg)), arg)
        chat_settings.allow_site(chat, site)
        return "links"
    if action == "chat" and arg in chat_settings.CHATTINESS:
        chat_settings.set(chat, "chattiness", arg)
        return "ai"
    if action == "p":
        from HELPERS.group_helpers import pause_group, resume_group
        if arg == "resume":
            resume_group(chat)
        else:
            pause_group(chat, int(arg) or None)
        return "pause"
    if action == "setlang":
        try:
            from CONFIG.LANGUAGES.language_router import language_router
            language_router.set_user_language(chat, arg)
        except Exception as e:
            logger.warning(f"[MENU] language change failed: {e}")
        return "lang"
    if action == "kbd" and chat > 0:
        import os
        from COMMANDS.keyboard_cmd import apply_keyboard_setting
        new = "OFF" if _keyboard_on(chat) else "2x3"
        os.makedirs(os.path.join("users", str(chat)), exist_ok=True)
        with open(os.path.join("users", str(chat), "keyboard.txt"), "w") as f:
            f.write(new)
        apply_keyboard_setting(app, chat, new, user_id=chat)
        return "priv"
    return "main"
