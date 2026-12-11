# Messages Configuration (Ukrainian)
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
#from CONFIG.config import Config

class Messages(object):
    #######################################################
    # Messages and errors
    #######################################################
    CREDITS_MSG = "<blockquote><i>Адміністрює</i> {managed_by}\n{credits_bots}</blockquote>\n<b>🌍 Змінити мову: /lang</b>"
    TO_USE_MSG = "<i>Щоб користуватися цим ботом, вам потрібно підписатися на Telegram-канал {required_channel}.</i>\nПісля того як ви приєднаєтеся до каналу, <b>надішліть посилання на відео ще раз, і бот завантажить його для вас</b> ❤️\n\n<blockquote>P.S. Завантаження 🔞NSFW-контенту та файлів із ☁️Cloud Storage є платним! 1⭐️ = $0.02</blockquote>\n<blockquote>P.P.S. ‼️ Не відписуйтеся від каналу — інакше отримаєте бан на використання бота ⛔️</blockquote>"

    ERROR1 = "Посилання не знайдено. Будь ласка, введіть URL з <b>https://</b> або <b>http://</b>"

    PLAYLIST_HELP_MSG = """
<blockquote expandable>📋 <b>Плейлисти (yt-dlp)</b>

Щоб завантажити плейлист, надішліть URL з діапазоном <code>*початок*кінець</code> у кінці. Наприклад: <code>URL*1*5</code> (перші 5 відео з 1 по 5 включно). <code>URL*-1*-5</code> (останні 5 відео з 1 по 5 включно).
Або використовуйте <code>/vid ВІД-ДО URL</code>. Наприклад: <code>/vid 3-7 URL</code> (завантажує відео з 3 по 7 включно з початку). <code>/vid -3-7 URL</code> (завантажує відео з 3 по 7 включно з кінця). Також працює для команди <code>/audio</code>.

<b>Приклади:</b>

🟥 <b>Діапазон відео з YouTube-плейлиста:</b> (потрібні 🍪)
<code>https://youtu.be/playlist?list=PL...*1*5</code>
(завантажує відео з 1 по 5 включно)
🟥 <b>Одне відео з YouTube-плейлиста:</b> (потрібні 🍪)
<code>https://youtu.be/playlist?list=PL...*3*3</code>
(завантажує лише 3-тє відео)

⬛️ <b>Профіль TikTok:</b> (потрібні ваші 🍪)
<code>https://www.tiktok.com/@USERNAME*1*10</code>
(завантажує перші 10 відео з профілю користувача)

🟪 <b>Історії Instagram:</b> (потрібні ваші 🍪)
<code>https://www.instagram.com/stories/USERNAME*1*3</code>
(завантажує перші 3 історії)
<code>https://www.instagram.com/stories/highlights/123...*1*10</code>
(завантажує перші 10 історій з альбому)

🟦 <b>Відео VK:</b>
<code>https://vkvideo.ru/@PAGE_NAME*1*3</code>
(завантажує перші 3 відео з профілю користувача/групи)

⬛️<b>Канали Rutube:</b>
<code>https://rutube.ru/channel/CHANNEL_ID/videos*2*4</code>
(завантажує відео з 2 по 4 включно з каналу)

🟪 <b>Кліпи Twitch:</b>
<code>https://www.twitch.tv/USERNAME/clips*1*3</code>
(завантажує перші 3 кліпи з каналу)

🟦 <b>Групи Vimeo:</b>
<code>https://vimeo.com/groups/GROUP_NAME/videos*1*2</code>
(завантажує перші 2 відео з групи)

🟧 <b>Моделі Pornhub:</b>
<code>https://www.pornhub.org/model/MODEL_NAME*1*2</code>
(завантажує перші 2 відео з профілю моделі)
<code>https://www.pornhub.com/video/search?search=YOUR+PROMPT*1*3</code>
(завантажує перші 3 відео з результатів пошуку за вашим запитом)

і так далі...
див. <a href=\"https://raw.githubusercontent.com/yt-dlp/yt-dlp/refs/heads/master/supportedsites.md\">список підтримуваних сайтів</a>
</blockquote>

<blockquote expandable>🖼 <b>Зображення (gallery-dl)</b>

Використовуйте <code>/img URL</code>, щоб завантажувати зображення/фото/альбоми з багатьох платформ.

<b>Приклади:</b>
<code>/img https://vk.com/wall-160916577_408508</code>
<code>/img https://2ch.hk/fd/res/1747651.html</code>
<code>/img https://x.com/username/status/1234567890123456789</code>
<code>/img https://imgur.com/a/abc123</code>

<b>Діапазони:</b>
<code>/img 11-20 https://example.com/album</code> — елементи 11..20
<code>/img 11- https://example.com/album</code> — з 11-го до кінця (або до ліміту бота)

<i>Підтримувані платформи включають vk, 2ch, 35photo, 4chan, 500px, ArtStation, Boosty, Civitai, Cyberdrop, DeviantArt, Discord, Facebook, Fansly, Instagram, Pinterest, Reddit, TikTok, Tumblr, Twitter/X, JoyReactor тощо. Повний список:</i>
<a href=\"https://raw.githubusercontent.com/mikf/gallery-dl/refs/heads/master/docs/supportedsites.md\">підтримувані сайти gallery-dl</a>
</blockquote>
"""
    HELP_MSG = """
<blockquote>🎬 <b>Бот для завантаження відео — Довідка</b>

📥 <b>Основне використання:</b>
• Надішліть будь-яке посилання → бот завантажить його
  <i>бот автоматично спробує завантажити відео через yt-dlp і зображення через gallery-dl.</i>
• <code>/audio URL</code> → витягти аудіо
• <code>/link [якість] URL</code> → отримати прямі посилання
• <code>/proxy</code> → увімкнути/вимкнути проксі для всіх завантажень
• Дайте відповідь на відео текстом → змінити підпис

📋 <b>Плейлисти та діапазони:</b>
• <code>URL*1*5</code> → завантажити перші 5 відео
• <code>URL*-1*-5</code> → завантажити останні 5 відео
• <code>/vid 3-7 URL</code> → стає <code>URL*3*7</code>
• <code>/vid -3-7 URL</code> → стає <code>URL*-3*-7</code>

🍪 <b>Cookies та приватні:</b>
• Завантажте *.txt cookie для приватних відео
• <code>/cookie [сервіс]</code> → завантажити cookies (youtube/tiktok/x/custom)
• <code>/cookie youtube 1</code> → вибрати джерело за індексом (1–N)
• <code>/cookies_from_browser</code> → витягти з браузера
• <code>/check_cookie</code> → перевірити cookie
• <code>/save_as_cookie</code> → зберегти текст як cookie

🧹 <b>Очищення:</b>
• <code>/clean</code> → лише медіафайли
• <code>/clean all</code> → усе
• <code>/clean cookies/logs/tags/format/split/mediainfo/sub/keyboard</code>

⚙️ <b>Налаштування:</b>
• <code>/settings</code> → меню налаштувань
• <code>/format</code> → якість і формат
• <code>/split</code> → розділити відео на частини
• <code>/mediainfo on/off</code> → інформація про медіа
• <code>/nsfw off</code> → розмивати 18+, <code>/nsfw on</code> → без розмиття
• <code>/tags</code> → перегляд збережених тегів
• <code>/subs on/off</code> → субтитри
• <code>/keyboard</code> → клавіатура (OFF/1x3/2x3)

🏷️ <b>Теги:</b>
• Додайте <code>#тег1#тег2</code> після URL
• Теги з'являються в підписах
• <code>/tags</code> → перегляд усіх тегів

🔗 <b>Прямі посилання:</b>
• <code>/link URL</code> → найкраща якість
• <code>/link [144-4320]/720p/1080p/4k/8k URL</code> → конкретна якість

⚙️ <b>Швидкі команди:</b>
• <code>/format [144-4320]/720p/1080p/4k/8k/best/ask/id 134</code> → встановити якість
• <code>/keyboard off/1x3/2x3/full</code> → розкладка клавіатури
• <code>/split 100mb-2000mb</code> → змінити розмір частини
• <code>/subs off/ru/en auto</code> → мова субтитрів
• <code>/list URL</code> → список доступних форматів
• <code>/mediainfo on/off</code> → увімк./вимк. медіаінфо
• <code>/proxy on/off</code> → увімкнути/вимкнути проксі для всіх завантажень

👥 <b>У групі:</b>
• <code>/menu</code> → налаштування бота (скачування, балачки, пауза, мова)
• <code>/pause 30</code> / <code>/resume</code> → пауза в скачуванні
• <code>/stop</code> → зупинити чергу
• <code>/links on/off</code> → посилання тут качаються / тільки балачки (адміни)
• <code>/catchup</code> → докачати пропущені посилання (адміни)

🤖 <b>Балачки (ШІ):</b> якщо власник підключив ШІ, бот спілкується в групі як учасник чату. Звертайтесь до нього словами: попросити паузу, не качати якийсь сайт тощо. Увімкнути чи вимкнути: <code>/menu</code>.

📊 <b>Інформація:</b>
• <code>/usage</code> → історія завантажень
• <code>/search</code> → пошук через @vid

🖼 <b>Зображення:</b>
• <code>URL</code> → завантажити зображення за URL
• <code>/img URL</code> → завантажити зображення за URL
• <code>/img 11-20 URL</code> → завантажити конкретний діапазон
• <code>/img 11- URL</code> → завантажити з 11-го до кінця

👨‍💻 <i>Developer:</i> @upekshaip
🤝 <i>Contributor:</i> @IIlIlIlIIIlllIIlIIlIllIIllIlIIIl
</blockquote>
    """

    # Version 1.0.0 - Добавлен SAVE_AS_COOKIE_HINT для подсказки по /save_as_cookie
    SAVE_AS_COOKIE_HINT = (
        "Просто збережіть ваш cookie як <b><u>cookie.txt</u></b> і надішліть його боту як документ.\n\n"
        "Ви також можете надіслати cookies звичайним текстом за допомогою команди <b><u>/save_as_cookie</u></b>.\n"
        "<b>Використання <b><u>/save_as_cookie</u></b>:</b>\n\n"
        "<pre>"
        "/save_as_cookie\n"
        "# Netscape HTTP Cookie File\n"
        "# http://curl.haxx.se/rfc/cookie_spec.html\n"
        "# This file was generated by Cookie-Editor\n"
        ".youtube.com  TRUE  /  FALSE  111  ST-xxxxx  session_logininfo=AAA\n"
        ".youtube.com  TRUE  /  FALSE  222  ST-xxxxx  session_logininfo=BBB\n"
        ".youtube.com  TRUE  /  FALSE  33333  ST-xxxxx  session_logininfo=CCC\n"
        "</pre>\n"
        "<blockquote>"
        "<b><u>Інструкції:</u></b>\n"
        "https://t.me/tg_ytdlp/203 \n"
        "https://t.me/tg_ytdlp/214 "
        "</blockquote>"
    )

    # Search command message (Russian)
    SEARCH_MSG = """
🔍 <b>Пошук відео</b>

Натисніть кнопку нижче, щоб активувати вбудований пошук через @vid.

<blockquote>На ПК просто введіть <b>"@vid Ваш_Пошуковий_Запит"</b> у будь-якому чаті.</blockquote>
    """

    # Settings and Hints (Russian)


    IMG_HELP_MSG = (
        "<b>🖼 Команда завантаження зображень</b>\n\n"
        "Використання: <code>/img URL</code>\n\n"
        "<b>Приклади:</b>\n"
        "• <code>/img https://example.com/image.jpg</code>\n"
        "• <code>/img 11-20 https://example.com/album</code>\n"
        "• <code>/img 11- https://example.com/album</code>\n"
        "• <code>/img https://vk.com/wall-160916577_408508</code>\n"
        "• <code>/img https://2ch.hk/fd/res/1747651.html</code>\n"
        "• <code>/img https://imgur.com/abc123</code>\n\n"
        "<b>Підтримувані платформи (приклади):</b>\n"
        "<blockquote>vk, 2ch, 35photo, 4chan, 500px, ArtStation, Boosty, Civitai, Cyberdrop, DeviantArt, Discord, Facebook, Fansly, Instagram, Patreon, Pinterest, Reddit, TikTok, Tumblr, Twitter/X, JoyReactor тощо — <a href=\"https://github.com/mikf/gallery-dl/blob/master/docs/supportedsites.md\">повний список</a></blockquote>"
        "Також див.: "
    )

    LINK_HINT_MSG = (
        "Отримати прямі посилання на відео з вибором якості.\n\n"
        "Використання: /link + URL \n\n"
        "(наприклад: /link https://youtu.be/abc123)\n"
        "(наприклад: /link 720 https://youtu.be/abc123)"
    )

    # Add bot to group command message
    ADD_BOT_TO_GROUP_MSG = """
🤖 <b>Додати бота в групу</b>

Додайте моїх ботів у ваші групи, щоб отримати розширені функції та збільшені ліміти!
————————————
📊 <b>Поточні БЕЗКОШТОВНІ ліміти (в ПП бота):</b>
<blockquote>•🗑 Безладне сміття з усіх файлів без сортування 👎
• Макс. розмір 1 файлу: <b>8 ГБ</b>
• Макс. якість 1 файлу: <b>БЕЗЛІМІТ</b>
• Макс. тривалість 1 файлу: <b>БЕЗЛІМІТ</b>
• Макс. кількість завантажень: <b>БЕЗЛІМІТ</b>
• Макс. елементів плейлиста за 1 раз: <b>50</b>
• Макс. відео TikTok за 1 раз: <b>500</b>
• Макс. зображень за 1 раз: <b>1000</b>
• Макс. час 1 завантаження: <b>2 години</b>
• 🔞 NSFW-контент платний! 1⭐️ = $0.02
• 🆓 УСІ ІНШІ МЕДІА ПОВНІСТЮ БЕЗКОШТОВНІ
• 📝 Усі логи контенту та кешування в мої лог-канали для миттєвого репосту при повторному завантаженні</blockquote>

💬<b>Ці ліміти лише для відео із субтитрами:</b>
<blockquote>• Макс. тривалість відео+субтитри: <b>1.5 години</b>
• Макс. розмір відео+субтитри: <b>500 МБ</b>
• Макс. якість відео+субтитри: <b>720p</b></blockquote>
————————————
🚀 <b>Переваги платної групи (2️⃣x ліміти):</b>
<blockquote>•  🗂 Структуроване охайне медіасховище, відсортоване за темами 👍
•  📁 Боти відповідають у темі, в якій ви їх викликаєте
•  📌 Автозакріплення статусного повідомлення з прогресом завантаження
•  🖼 Команда /img завантажує медіа альбомами по 10 елементів
• Макс. розмір 1 файлу: <b>16 ГБ</b> ⬆️
• Макс. елементів плейлиста за 1 раз: <b>100</b> ⬆️
• Макс. відео TikTok за 1 раз: 1000 ⬆️
• Макс. зображень за 1 раз: 2000 ⬆️
• Макс. час 1 завантаження: <b>4 години</b> ⬆️
• 🔞 NSFW-контент: безкоштовно з повними метаданими 🆓
• 📢 Для груп не потрібно підписуватися на мій канал
• 👥 Усі учасники групи отримають доступ до платних функцій!
• 🗒 Жодних логів / жодного кешу в мої лог-канали! Ви можете вимкнути копіювання/репост у налаштуваннях групи</blockquote>

💬 <b>2️⃣x ліміти для відео із субтитрами:</b>
<blockquote>• Макс. тривалість відео+субтитри: <b>3 години</b> ⬆️
• Макс. розмір відео+субтитри: <b>1000 МБ</b> ⬆️
• Макс. якість відео+субтитри: <b>1080p</b> ⬆️</blockquote>
————————————
💰 <b>Ціни та налаштування:</b>
<blockquote>• Ціна: <b>$5/місяць</b> за 1 бота в групі
• Налаштування: зв'яжіться з @iilililiiillliiliililliilliliiil
• Оплата: 💎TON або інші методи💲
• Підтримка: повна технічна підтримка включена</blockquote>
————————————
Ви можете додати моїх ботів у вашу групу, щоб розблокувати безкоштовний 🔞<b>NSFW</b> і подвоїти (x2️⃣) усі ліміти.
Зв'яжіться зі мною, якщо хочете, щоб я дозволив вашій групі користуватися моїми ботами @iilililiiillliiliililliilliliiil
————————————
💡<b>ПОРАДА:</b> <blockquote>Ви можете скинутися грошима з будь-якою кількістю ваших друзів (наприклад, 100 осіб) і зробити 1 покупку для всієї групи — УСІ УЧАСНИКИ ГРУПИ ОТРИМАЮТЬ ПОВНИЙ НЕОБМЕЖЕНИЙ ДОСТУП до всіх функцій ботів у цій групі всього за <b>0.05$</b></blockquote>
    """

    # NSFW Command Messages
    NSFW_ON_MSG = """
🔞 <b>NSFW-режим: УВІМК✅</b>

• NSFW-контент відображатиметься без розмиття.
• Спойлери не застосовуватимуться до NSFW-медіа.
• Контент буде видно одразу

<i>Використовуйте /nsfw off, щоб увімкнути розмиття</i>
    """

    NSFW_OFF_MSG = """
🔞 <b>NSFW-режим: ВИМК</b>

⚠️ <b>Розмиття увімкнено</b>
• NSFW-контент буде приховано під спойлером
• Для перегляду потрібно буде натиснути на медіа
• Спойлери застосовуватимуться до NSFW-медіа.

<i>Використовуйте /nsfw on, щоб вимкнути розмиття</i>
    """

    NSFW_INVALID_MSG = """
❌ <b>Неправильний параметр</b>

Використовуйте:
• <code>/nsfw on</code> - вимкнути розмиття
• <code>/nsfw off</code> - увімкнути розмиття
    """

    # UI Messages - Status and Progress
    CHECKING_CACHE_MSG = "🔄 <b>Перевірка кешу...</b>\n\n<code>{url}</code>"
    PROCESSING_MSG = "🔄 Обробка..."
    DOWNLOADING_MSG = "📥 <b>Завантаження медіа...</b>\n\n"

    DOWNLOADING_IMAGE_MSG = "📥 <b>Завантаження зображення...</b>\n\n"

    DOWNLOAD_COMPLETE_MSG = "✅ <b>Завантаження завершено</b>\n\n"

    # Download status messages
    DOWNLOADED_STATUS_MSG = "Завантажено:"
    SENT_STATUS_MSG = "Надіслано:"
    PENDING_TO_SEND_STATUS_MSG = "Очікує надсилання:"
    TITLE_LABEL_MSG = "Назва:"
    MEDIA_COUNT_LABEL_MSG = "Кількість медіа:"
    AUDIO_DOWNLOAD_FINISHED_PROCESSING_MSG = "Завантаження завершено, обробка аудіо..."
    VIDEO_PROCESSING_MSG = "📽 Відео обробляється..."
    WAITING_HOURGLASS_MSG = "⌛️"

    # Cache Messages
    SENT_FROM_CACHE_MSG = "✅ <b>Надіслано з кешу</b>\n\nНадіслано альбомів: <b>{count}</b>"
    VIDEO_SENT_FROM_CACHE_MSG = "✅ Відео успішно надіслано з кешу."
    PLAYLIST_SENT_FROM_CACHE_MSG = "✅ Відео плейлиста надіслано з кешу ({cached}/{total} файлів)."
    CACHE_PARTIAL_MSG = "📥 {cached}/{total} відео надіслано з кешу, завантажуємо відсутні..."
    CACHE_CONTINUING_DOWNLOAD_MSG = "✅ Надіслано з кешу: {cached}\n🔄 Продовжуємо завантаження..."
    FALLBACK_ANALYZE_MEDIA_MSG = "🔄 Не вдалося проаналізувати медіа, продовжуємо з максимально допустимим діапазоном (1-{fallback_limit})..."
    FALLBACK_DETERMINE_COUNT_MSG = "🔄 Не вдалося визначити кількість медіа, продовжуємо з максимально допустимим діапазоном (1-{total_limit})..."
    FALLBACK_SPECIFIED_RANGE_MSG = "🔄 Не вдалося визначити загальну кількість медіа, продовжуємо із зазначеним діапазоном {start}-{end}..."

    # Error Messages
    INVALID_URL_MSG = "❌ <b>Неправильний URL</b>\n\nБудь ласка, вкажіть дійсний URL, що починається з http:// або https://"

    ERROR_OCCURRED_MSG = "❌ <b>Сталася помилка</b>\n\n<code>{url}</code>\n\nПомилка: {error}"

    ERROR_SENDING_VIDEO_MSG = "❌ Помилка надсилання відео: {error}"
    ERROR_UNKNOWN_MSG = "❌ Невідома помилка: {error}"
    ERROR_NO_DISK_SPACE_MSG = "❌ Недостатньо місця на диску для завантаження відео."
    ERROR_FILE_SIZE_LIMIT_MSG = "❌ Розмір файлу перевищує ліміт {limit} ГБ. Будь ласка, виберіть менший файл у допустимих межах."

    ERROR_GETTING_LINK_MSG = "❌ <b>Помилка отримання посилання:</b>\n{error}"

    # Telegram Rate Limit Messages
    RATE_LIMIT_WITH_TIME_MSG = "⚠️ Telegram обмежив надсилання повідомлень.\n⏳ Будь ласка, зачекайте: {time}\nЩоб оновити таймер, надішліть URL ще 2 рази."
    RATE_LIMIT_NO_TIME_MSG = "⚠️ Telegram обмежив надсилання повідомлень.\n⏳ Будь ласка, зачекайте: \nЩоб оновити таймер, надішліть URL ще 2 рази."

    # Subtitles Messages
    SUBTITLES_FAILED_MSG = "⚠️ Не вдалося завантажити субтитри"

    # Video Processing Messages

    # Stream/Link Messages
    STREAM_LINKS_TITLE_MSG = "🔗 <b>Прямі посилання на потік</b>\n\n"
    STREAM_TITLE_MSG = "📹 <b>Назва:</b> {title}\n"
    STREAM_DURATION_MSG = "⏱ <b>Тривалість:</b> {duration} с\n"


    # Download Progress Messages

    # Quality Selection Messages

    # NSFW Paid Content Messages

    # Callback Error Messages
    ERROR_ORIGINAL_NOT_FOUND_MSG = "❌ Помилка: вихідне повідомлення не знайдено."

    # Tags Error Messages
    TAG_FORBIDDEN_CHARS_MSG = "❌ Тег #{tag} містить заборонені символи. Дозволено лише літери, цифри та _.\nБудь ласка, використовуйте: {example}"

    # Playlist Messages
    PLAYLIST_SENT_MSG = "✅ Відео плейлиста надіслано: {sent}/{total} файлів."
    PLAYLIST_CACHE_SENT_MSG = "✅ Надіслано з кешу: {cached}/{total} файлів."

    # Failed Stream Messages
    FAILED_STREAM_LINKS_MSG = "❌ Не вдалося отримати посилання на потік"

    # new messages
    # Browser Cookie Messages
    SELECT_BROWSER_MSG = "Виберіть браузер для завантаження cookies:"
    SELECT_BROWSER_NO_BROWSERS_MSG = "У цій системі браузери не знайдено. Ви можете завантажити cookies з віддаленого URL або відстежувати стан браузера:"
    BROWSER_MONITOR_HINT_MSG = "🌐 <b>Відкрити браузер</b> - щоб відстежувати стан браузера в міні-застосунку"
    BROWSER_OPEN_BUTTON_MSG = "🌐 Відкрити браузер"
    DOWNLOAD_FROM_URL_BUTTON_MSG = "📥 Завантажити cookie з URL"
    COOKIE_YT_FALLBACK_SAVED_MSG = "✅ Файл cookie YouTube завантажено через резервне джерело та збережено як cookie.txt"
    COOKIES_NO_BROWSERS_NO_URL_MSG = "❌ Підтримуваних браузерів не знайдено, і COOKIE_URL не налаштовано. Використовуйте /cookie або завантажте cookie.txt."
    COOKIE_FALLBACK_URL_NOT_TXT_MSG = "❌ Резервний COOKIE_URL має вказувати на .txt файл."
    COOKIE_FALLBACK_TOO_LARGE_MSG = "❌ Резервний файл cookie завеликий (>100KB)."
    COOKIE_FALLBACK_UNAVAILABLE_MSG = "❌ Резервне джерело cookie недоступне (статус {status}). Спробуйте /cookie або завантажте cookie.txt."
    COOKIE_FALLBACK_ERROR_MSG = "❌ Помилка завантаження резервного cookie. Спробуйте /cookie або завантажте cookie.txt."
    COOKIE_FALLBACK_UNEXPECTED_MSG = "❌ Неочікувана помилка під час завантаження резервного cookie."
    BTN_CLOSE = "🔚Закрити"

    # Args command messages
    ARGS_INVALID_BOOL_MSG = "❌ Неправильне булеве значення"
    ARGS_CLOSED_MSG = "Закрито"
    ARGS_ALL_RESET_MSG = "✅ Усі аргументи скинуто"
    ARGS_RESET_ERROR_MSG = "❌ Помилка скидання аргументів"
    ARGS_INVALID_PARAM_MSG = "❌ Неправильний параметр"
    ARGS_BOOL_SET_MSG = "Встановлено в {value}"
    ARGS_BOOL_ALREADY_SET_MSG = "Вже встановлено в {value}"
    ARGS_INVALID_SELECT_MSG = "❌ Неправильне значення вибору"
    ARGS_VALUE_SET_MSG = "Встановлено в {value}"
    ARGS_VALUE_ALREADY_SET_MSG = "Вже встановлено в {value}"
    ARGS_PARAM_DESCRIPTION_MSG = "<b>📝 {description}</b>\n\n"
    ARGS_CURRENT_VALUE_MSG = "<b>Поточне значення:</b> <code>{current_value}</code>\n\n"
    ARGS_XFF_EXAMPLES_MSG = "<b>Приклади:</b>\n• <code>default</code> - Використовувати стратегію XFF за замовчуванням\n• <code>never</code> - Ніколи не використовувати заголовок XFF\n• <code>US</code> - Код країни США\n• <code>GB</code> - Код країни Велика Британія\n• <code>DE</code> - Код країни Німеччина\n• <code>FR</code> - Код країни Франція\n• <code>JP</code> - Код країни Японія\n• <code>192.168.1.0/24</code> - IP-блок (CIDR)\n• <code>10.0.0.0/8</code> - Приватний IP-діапазон\n• <code>203.0.113.0/24</code> - Публічний IP-блок\n\n"
    ARGS_XFF_NOTE_MSG = "<b>Примітка:</b> Це замінює опції --geo-bypass. Використовуйте будь-який 2-літерний код країни або IP-блок у нотації CIDR.\n\n"
    ARGS_EXAMPLE_MSG = "<b>Приклад:</b> <code>{placeholder}</code>\n\n"
    ARGS_SEND_VALUE_MSG = "Будь ласка, надішліть нове значення."
    ARGS_NUMBER_PARAM_MSG = "<b>🔢 {description}</b>\n\n"
    ARGS_RANGE_MSG = "<b>Діапазон:</b> {min_val} - {max_val}\n\n"
    ARGS_SEND_NUMBER_MSG = "Будь ласка, надішліть число."
    ARGS_JSON_PARAM_MSG = "<b>🔧 {description}</b>\n\n"
    ARGS_HTTP_HEADERS_EXAMPLES_MSG = "<b>Приклади:</b>\n<code>{placeholder}</code>\n<code>{{\"X-API-Key\": \"your-key\"}}</code>\n<code>{{\"Authorization\": \"Bearer token\"}}</code>\n<code>{{\"Accept\": \"application/json\"}}</code>\n<code>{{\"X-Custom-Header\": \"value\"}}</code>\n\n"
    ARGS_HTTP_HEADERS_NOTE_MSG = "<b>Примітка:</b> Ці заголовки буде додано до наявних заголовків Referer і User-Agent.\n\n"
    ARGS_CURRENT_ARGS_MSG = "<b>📋 Поточні аргументи yt-dlp:</b>\n\n"
    ARGS_MENU_DESCRIPTION_MSG = "• ✅/❌ <b>Boolean</b> - Перемикачі True/False\n• 📋 <b>Select</b> - Вибір з опцій\n• 🔢 <b>Numeric</b> - Числове введення\n• 📝🔧 <b>Text</b> - Текстове/JSON введення</blockquote>\n\nЦі налаштування буде застосовано до всіх ваших завантажень."

    # Локализованные названия параметров для отображения
    ARGS_PARAM_NAMES = {
        "force_ipv6": "Примусові IPv6-підключення",
        "force_ipv4": "Примусові IPv4-підключення",
        "no_live_from_start": "Не завантажувати прямі трансляції з початку",
        "live_from_start": "Завантажувати прямі трансляції з початку",
        "no_check_certificates": "Вимкнути перевірку HTTPS-сертифіката",
        "check_certificate": "Перевіряти SSL-сертифікат",
        "no_playlist": "Завантажувати лише одне відео, не плейлист",
        "embed_metadata": "Вбудувати метадані у відеофайл",
        "embed_thumbnail": "Вбудувати мініатюру у відеофайл",
        "write_thumbnail": "Записати мініатюру у файл",
        "ignore_errors": "Ігнорувати помилки завантаження і продовжувати",
        "legacy_server_connect": "Дозволити застарілі підключення до сервера",
        "concurrent_fragments": "Кількість одночасних фрагментів для завантаження",
        "xff": "Стратегія заголовка X-Forwarded-For",
        "user_agent": "Заголовок User-Agent",
        "impersonate": "Імітація браузера",
        "referer": "Заголовок Referer",
        "geo_bypass": "Обхід географічних обмежень",
        "hls_use_mpegts": "Використовувати MPEG-TS для HLS",
        "no_part": "Не використовувати .part файли",
        "no_continue": "Не відновлювати часткові завантаження",
        "audio_format": "Формат аудіо",
        "video_format": "Формат відео",
        "merge_output_format": "Формат об'єднання",
        "send_as_file": "Надсилати як файл",
        "username": "Ім'я користувача",
        "password": "Пароль",
        "twofactor": "Код двофакторної автентифікації",
        "min_filesize": "Мінімальний розмір файлу (МБ)",
        "max_filesize": "Максимальний розмір файлу (МБ)",
        "playlist_items": "Елементи плейлиста",
        "date": "Дата",
        "datebefore": "Дата до",
        "dateafter": "Дата після",
        "http_headers": "HTTP-заголовки",
        "sleep_interval": "Інтервал затримки",
        "max_sleep_interval": "Максимальний інтервал затримки",
        "retries": "Кількість повторів",
        "http_chunk_size": "Розмір HTTP-чанка",
        "sleep_subtitles": "Затримка для субтитрів"
    }
    ARGS_CONFIG_TITLE_MSG = "<b>⚙️ Конфігурація аргументів yt-dlp</b>\n\n<blockquote>📋 <b>Групи:</b>\n{groups_msg}"
    ARGS_MENU_TEXT = (
        "<b>⚙️ Конфігурація аргументів yt-dlp</b>\n\n"
        "<blockquote>📋 <b>Групи:</b>\n"
        "• ✅/❌ <b>Boolean</b> - Перемикачі True/False\n"
        "• 📋 <b>Select</b> - Вибір з опцій\n"
        "• 🔢 <b>Numeric</b> - Числове введення\n"
        "• 📝🔧 <b>Text</b> - Текстове/JSON введення</blockquote>\n\n"
        "Ці налаштування буде застосовано до всіх ваших завантажень."
    )

    # Additional missing messages
    PLEASE_WAIT_MSG = "⏳ Будь ласка, зачекайте..."
    ERROR_OCCURRED_SHORT_MSG = "❌ Сталася помилка"

    # Args command messages (continued)
    ARGS_INPUT_TIMEOUT_MSG = "⏰ Режим введення автоматично закрито через неактивність (5 хвилин)."
    ARGS_INPUT_DANGEROUS_MSG = "❌ Введення містить потенційно небезпечний вміст: {pattern}"
    ARGS_INPUT_TOO_LONG_MSG = "❌ Введення задовге (макс. 1000 символів)"
    ARGS_INVALID_URL_MSG = "❌ Неправильний формат URL. Має починатися з http:// або https://"
    ARGS_INVALID_JSON_MSG = "❌ Неправильний формат JSON"
    ARGS_NUMBER_RANGE_MSG = "❌ Число має бути в межах від {min_val} до {max_val}"
    ARGS_INVALID_NUMBER_MSG = "❌ Неправильний формат числа"
    ARGS_DATE_FORMAT_MSG = "❌ Дата має бути у форматі YYYYMMDD (наприклад, 20230930)"
    ARGS_YEAR_RANGE_MSG = "❌ Рік має бути в межах від 1900 до 2100"
    ARGS_MONTH_RANGE_MSG = "❌ Місяць має бути в межах від 01 до 12"
    ARGS_DAY_RANGE_MSG = "❌ День має бути в межах від 01 до 31"
    ARGS_INVALID_DATE_MSG = "❌ Неправильний формат дати"
    ARGS_INVALID_XFF_MSG = "❌ XFF має бути 'default', 'never', код країни (наприклад, US) або IP-блок (наприклад, 192.168.1.0/24)"
    ARGS_NO_CUSTOM_MSG = "Користувацькі аргументи не встановлено. Усі параметри використовують значення за замовчуванням."
    ARGS_RESET_SUCCESS_MSG = "✅ Усі аргументи скинуто до значень за замовчуванням."
    ARGS_TEXT_TOO_LONG_MSG = "❌ Текст задовгий. Максимум 500 символів."
    ARGS_ERROR_PROCESSING_MSG = "❌ Помилка обробки введення. Будь ласка, спробуйте ще раз."
    ARGS_BOOL_INPUT_MSG = "❌ Будь ласка, введіть 'True' або 'False' для опції Send As File."
    ARGS_INVALID_NUMBER_INPUT_MSG = "❌ Будь ласка, вкажіть дійсне число."
    ARGS_BOOL_VALUE_REQUEST_MSG = "Будь ласка, надішліть <code>True</code> або <code>False</code>, щоб увімкнути/вимкнути цю опцію."
    ARGS_JSON_VALUE_REQUEST_MSG = "Будь ласка, надішліть дійсний JSON."

    # Tags command messages
    TAGS_NO_TAGS_MSG = "У вас поки немає тегів."
    TAGS_MESSAGE_CLOSED_MSG = "Повідомлення з тегами закрито."

    # Subtitles command messages
    SUBS_DISABLED_MSG = "✅ Субтитри вимкнено, режим Always Ask вимкнено."
    SUBS_ALWAYS_ASK_ENABLED_MSG = "✅ Субтитри Always Ask увімкнено."
    SUBS_LANGUAGE_SET_MSG = "✅ Мову субтитрів встановлено: {flag} {name}"
    SUBS_WARNING_MSG = (
        "<blockquote>❗️ПОПЕРЕДЖЕННЯ: через високе навантаження на CPU ця функція дуже повільна (майже в реальному часі) і обмежена:\n"
        "- 720p максимальна якість\n"
        "- 1.5 години максимальна тривалість\n"
        "- 500мб максимальний розмір відео</blockquote>\n\n"
    )
    SUBS_QUICK_COMMANDS_MSG = (
        "<b>Швидкі команди:</b>\n"
        "• <code>/subs off</code> - вимкнути субтитри\n"
        "• <code>/subs on</code> - увімкнути режим Always Ask\n"
        "• <code>/subs ru</code> - встановити мову\n"
        "• <code>/subs ru auto</code> - встановити мову з AUTO/TRANS"
    )
    SUBS_DISABLED_STATUS_MSG = "🚫 Субтитри вимкнено"
    SUBS_SELECTED_LANGUAGE_MSG = "{flag} Вибрана мова: {name}{auto_text}"
    SUBS_DOWNLOADING_MSG = "💬 Завантаження субтитрів..."
    SUBS_DISABLED_ERROR_MSG = "❌ Субтитри вимкнено. Використовуйте /subs для налаштування."
    SUBS_YOUTUBE_ONLY_MSG = "❌ Завантаження субтитрів підтримується лише для YouTube."
    SUBS_CAPTION_MSG = (
        "<b>💬 Субтитри</b>\n\n"
        "<b>Відео:</b> {title}\n"
        "<b>Мова:</b> {lang}\n"
        "<b>Тип:</b> {type}\n\n"
        "{tags}"
    )
    SUBS_SENT_MSG = "💬 SRT-файл субтитрів надіслано користувачеві."
    SUBS_ERROR_PROCESSING_MSG = "❌ Помилка обробки файлу субтитрів."
    SUBS_ERROR_DOWNLOAD_MSG = "❌ Не вдалося завантажити субтитри."
    SUBS_ERROR_MSG = "❌ Помилка завантаження субтитрів: {error}"

    # Split command messages
    SPLIT_SIZE_SET_MSG = "✅ Розмір частини для розділення встановлено: {size}"
    SPLIT_INVALID_SIZE_MSG = (
        "❌ **Неправильний розмір!**\n\n"
        "**Допустимий діапазон:** від 100МБ до 2ГБ\n\n"
        "**Допустимі формати:**\n"
        "• від `100mb` до `2000mb` (мегабайти)\n"
        "• від `0.1gb` до `2gb` (гігабайти)\n\n"
        "**Приклади:**\n"
        "• `/split 100mb` - 100 мегабайт\n"
        "• `/split 500mb` - 500 мегабайт\n"
        "• `/split 1.5gb` - 1.5 гігабайта\n"
        "• `/split 2gb` - 2 гігабайти\n"
        "• `/split 2000mb` - 2000 мегабайт (2ГБ)\n\n"
        "**Попередні налаштування:**\n"
        "• `/split 250mb`, `/split 500mb`, `/split 1gb`, `/split 1.5gb`, `/split 2gb`"
    )
    SPLIT_MENU_TITLE_MSG = (
        "🎬 **Виберіть максимальний розмір частини для розділення відео:**\n\n"
        "**Діапазон:** від 100МБ до 2ГБ\n\n"
        "**Швидкі команди:**\n"
        "• `/split 100mb` - `/split 2000mb`\n"
        "• `/split 0.1gb` - `/split 2gb`\n\n"
        "**Приклади:** `/split 300mb`, `/split 1.2gb`, `/split 1500mb`"
    )
    SPLIT_MENU_CLOSED_MSG = "Меню закрито."

    # Settings command messages
    SETTINGS_TITLE_MSG = "<b>Налаштування бота</b>\n\nВиберіть категорію:"
    SETTINGS_MENU_CLOSED_MSG = "Меню закрито."
    SETTINGS_CLEAN_TITLE_MSG = "<b>🧹 Опції очищення</b>\n\nВиберіть, що очистити:"
    SETTINGS_COOKIES_TITLE_MSG = "<b>🍪 COOKIES</b>\n\nВиберіть дію:"
    SETTINGS_MEDIA_TITLE_MSG = "<b>🎞 МЕДІА</b>\n\nВиберіть дію:"
    SETTINGS_LOGS_TITLE_MSG = "<b>📖 ІНФОРМАЦІЯ</b>\n\nВиберіть дію:"
    SETTINGS_MORE_TITLE_MSG = "<b>⚙️ ДОДАТКОВІ КОМАНДИ</b>\n\nВиберіть дію:"
    SETTINGS_COMMAND_EXECUTED_MSG = "Команду виконано."
    SETTINGS_FLOOD_LIMIT_MSG = "⏳ Ліміт флуду. Спробуйте пізніше."
    SETTINGS_HINT_SENT_MSG = "Підказку надіслано."
    SETTINGS_SEARCH_HELPER_OPENED_MSG = "Помічника пошуку відкрито."
    SETTINGS_UNKNOWN_COMMAND_MSG = "Невідома команда."
    SETTINGS_HINT_CLOSED_MSG = "Підказку закрито."
    SETTINGS_HELP_SENT_MSG = "Надіслати довідку користувачеві"
    SETTINGS_MENU_OPENED_MSG = "Відкрито меню /settings"

    # Search command messages
    SEARCH_HELPER_CLOSED_MSG = "🔍 Помічника пошуку закрито"
    SEARCH_CLOSED_MSG = "Закрито"

    # Proxy command messages
    PROXY_ENABLED_MSG = "✅ Проксі {status}."
    PROXY_ERROR_SAVING_MSG = "❌ Помилка збереження налаштувань проксі."
    PROXY_MENU_TEXT_MSG = "Увімкнути чи вимкнути використання проксі-сервера для всіх операцій yt-dlp?"
    PROXY_MENU_TEXT_MULTIPLE_MSG = "Увімкнути чи вимкнути використання проксі-серверів ({count} доступно) для всіх операцій yt-dlp?\n\nПісля ввімкнення проксі вибиратимуться методом {method}."
    PROXY_MENU_CLOSED_MSG = "Меню закрито."
    PROXY_ENABLED_CONFIRM_MSG = "✅ Проксі увімкнено. Усі операції yt-dlp використовуватимуть проксі."
    PROXY_ENABLED_MULTIPLE_MSG = "✅ Проксі увімкнено. Усі операції yt-dlp використовуватимуть {count} проксі-серверів із методом вибору {method}."
    PROXY_DISABLED_MSG = "❌ Проксі вимкнено."
    PROXY_ERROR_SAVING_CALLBACK_MSG = "❌ Помилка збереження налаштувань проксі."
    PROXY_ENABLED_CALLBACK_MSG = "Проксі увімкнено."
    PROXY_DISABLED_CALLBACK_MSG = "Проксі вимкнено."

    # Other handlers messages
    AUDIO_WAIT_MSG = "⏰ ЗАЧЕКАЙТЕ, ПОКИ ЗАВЕРШИТЬСЯ ВАШЕ ПОПЕРЕДНЄ ЗАВАНТАЖЕННЯ"
    AUDIO_HELP_MSG = (
        "<b>🎧 Команда завантаження аудіо</b>\n\n"
        "Використання: <code>/audio URL</code>\n\n"
        "<b>Приклади:</b>\n"
        "• <code>/audio https://youtu.be/abc123</code>\n"
        "• <code>/audio https://www.youtube.com/watch?v=abc123</code>\n"
        "• <code>/audio https://www.youtube.com/playlist?list=PL123*1*10</code>\n"
        "• <code>/audio 1-10 https://www.youtube.com/playlist?list=PL123</code>\n\n"
        "Також див.: /vid, /img, /help, /playlist, /settings"
    )
    AUDIO_HELP_CLOSED_MSG = "Підказку щодо аудіо закрито."
    PLAYLIST_HELP_CLOSED_MSG = "Довідку щодо плейлистів закрито."
    USERLOGS_CLOSED_MSG = "Повідомлення з логами закрито."
    HELP_CLOSED_MSG = "Довідку закрито."

    # NSFW command messages
    NSFW_BLUR_SETTINGS_TITLE_MSG = "🔞 <b>Налаштування розмиття NSFW</b>\n\nNSFW-контент <b>{status}</b>.\n\nВиберіть, чи розмивати NSFW-контент:"
    NSFW_MENU_CLOSED_MSG = "Меню закрито."
    NSFW_BLUR_DISABLED_MSG = "Розмиття NSFW вимкнено."
    NSFW_BLUR_ENABLED_MSG = "Розмиття NSFW увімкнено."
    NSFW_BLUR_DISABLED_CALLBACK_MSG = "Розмиття NSFW вимкнено."
    NSFW_BLUR_ENABLED_CALLBACK_MSG = "Розмиття NSFW увімкнено."

    # MediaInfo command messages
    MEDIAINFO_ENABLED_MSG = "✅ MediaInfo {status}."
    MEDIAINFO_MENU_TITLE_MSG = "Увімкнути чи вимкнути надсилання MediaInfo для завантажених файлів?"
    MEDIAINFO_MENU_CLOSED_MSG = "Меню закрито."
    MEDIAINFO_ENABLED_CONFIRM_MSG = "✅ MediaInfo увімкнено. Після завантаження буде надіслано інформацію про файл."
    MEDIAINFO_DISABLED_MSG = "❌ MediaInfo вимкнено."
    MEDIAINFO_ENABLED_CALLBACK_MSG = "MediaInfo увімкнено."
    MEDIAINFO_DISABLED_CALLBACK_MSG = "MediaInfo вимкнено."

    # List command messages
    LIST_HELP_MSG = (
        "<b>📃 Список доступних форматів</b>\n\n"
        "Отримати доступні відео/аудіо формати для URL.\n\n"
        "<b>Використання:</b>\n"
        "<code>/list URL</code>\n\n"
        "<b>Приклади:</b>\n"
        "• <code>/list https://youtube.com/watch?v=123abc</code>\n"
        "• <code>/list https://youtube.com/playlist?list=123abc</code>\n\n"
        "<b>💡 Як використовувати ID форматів:</b>\n"
        "Після отримання списку використовуйте конкретний ID формату:\n"
        "• <code>/format id 401</code> - завантажити формат 401\n"
        "• <code>/format id401</code> - те саме\n"
        "• <code>/format id140 audio</code> - завантажити формат 140 як MP3-аудіо\n\n"
        "Ця команда покаже всі доступні формати, які можна завантажити."
    )
    LIST_PROCESSING_MSG = "🔄 Отримання доступних форматів..."
    LIST_INVALID_URL_MSG = "❌ Будь ласка, вкажіть дійсний URL, що починається з http:// або https://"
    LIST_CAPTION_MSG = (
        "📃 Доступні формати для:\n<code>{url}</code>\n\n"
        "💡 <b>Як встановити формат:</b>\n"
        "• <code>/format id 134</code> - Завантажити конкретний ID формату\n"
        "• <code>/format 720p</code> - Завантажити за якістю\n"
        "• <code>/format best</code> - Завантажити найкращу якість\n"
        "• <code>/format ask</code> - Завжди питати якість\n\n"
        "{audio_note}\n"
        "📋 Використовуйте ID формату зі списку вище"
    )
    LIST_AUDIO_FORMATS_MSG = (
        "🎵 <b>Лише аудіоформати:</b> {formats}\n"
        "• <code>/format id 140 audio</code> - Завантажити формат 140 як MP3-аудіо\n"
        "• <code>/format id140 audio</code> - те саме\n"
        "Ці формати буде завантажено як MP3-аудіофайли.\n\n"
    )
    LIST_ERROR_SENDING_MSG = "❌ Помилка надсилання файлу форматів: {error}"
    LIST_ERROR_GETTING_MSG = "❌ Не вдалося отримати формати:\n<code>{error}</code>"
    LIST_ERROR_OCCURRED_MSG = "❌ Сталася помилка під час обробки команди"
    LIST_ERROR_CALLBACK_MSG = "Сталася помилка"
    LIST_HOW_TO_USE_FORMAT_IDS_TITLE = "💡 Як використовувати ID форматів:\n"
    LIST_FORMAT_USAGE_INSTRUCTIONS = "Після отримання списку використовуйте конкретний ID формату:\n"
    LIST_FORMAT_EXAMPLE_401 = "• /format id 401 - завантажити формат 401\n"
    LIST_FORMAT_EXAMPLE_401_SHORT = "• /format id401 - те саме\n"
    LIST_FORMAT_EXAMPLE_140_AUDIO = "• /format id 140 audio - завантажити формат 140 як MP3-аудіо\n"
    LIST_FORMAT_EXAMPLE_140_AUDIO_SHORT = "• /format id140 audio - те саме\n"
    LIST_AUDIO_FORMATS_DETECTED = "🎵 Виявлено лише аудіоформати: {formats}\n"
    LIST_AUDIO_FORMATS_NOTE = "Ці формати буде завантажено як MP3-аудіофайли.\n"
    LIST_VIDEO_ONLY_FORMATS_MSG = "🎬 <b>Лише відеоформати:</b> {formats}\n"
    LIST_USE_FORMAT_ID_MSG = "📋 Використовуйте ID формату зі списку вище"

    # Link command messages
    LINK_USAGE_MSG = (
        "🔗 <b>Використання:</b>\n"
        "<code>/link [якість] URL</code>\n\n"
        "<b>Приклади:</b>\n"
        "<blockquote>"
        "• /link https://youtube.com/watch?v=... - найкраща якість\n"
        "• /link 720 https://youtube.com/watch?v=... - 720p або нижче\n"
        "• /link 720p https://youtube.com/watch?v=... - те саме\n"
        "• /link 4k https://youtube.com/watch?v=... - 4K або нижче\n"
        "• /link 8k https://youtube.com/watch?v=... - 8K або нижче"
        "</blockquote>\n\n"
        "<b>Якість:</b> від 1 до 10000 (наприклад, 144, 240, 720, 1080)"
    )
    LINK_INVALID_URL_MSG = "❌ Будь ласка, вкажіть дійсний URL"
    LINK_PROCESSING_MSG = "🔗 Отримання прямого посилання..."
    LINK_DURATION_MSG = "⏱ <b>Тривалість:</b> {duration} с\n"
    LINK_VIDEO_STREAM_MSG = "🎬 <b>Відеопотік:</b>\n<blockquote expandable><a href=\"{url}\">{url}</a></blockquote>\n\n"
    LINK_AUDIO_STREAM_MSG = "🎵 <b>Аудіопотік:</b>\n<blockquote expandable><a href=\"{url}\">{url}</a></blockquote>\n\n"

    # Keyboard command messages
    KEYBOARD_UPDATED_MSG = "🎹 **Налаштування клавіатури оновлено!**\n\nНове налаштування: **{setting}**"
    KEYBOARD_INVALID_ARG_MSG = (
        "❌ **Неправильний аргумент!**\n\n"
        "Допустимі опції: `off`, `1x3`, `2x3`, `full`\n\n"
        "Приклад: `/keyboard off`"
    )
    KEYBOARD_SETTINGS_MSG = (
        "🎹 **Налаштування клавіатури**\n\n"
        "Поточне: **{current}**\n\n"
        "Виберіть опцію:\n\n"
        "Або використовуйте: `/keyboard off`, `/keyboard 1x3`, `/keyboard 2x3`, `/keyboard full`"
    )
    KEYBOARD_ACTIVATED_MSG = "🎹 клавіатуру активовано!"
    KEYBOARD_HIDDEN_MSG = "⌨️ Клавіатуру приховано"
    KEYBOARD_1X3_ACTIVATED_MSG = "📱 Клавіатуру 1x3 активовано!"
    KEYBOARD_2X3_ACTIVATED_MSG = "📱 Клавіатуру 2x3 активовано!"
    KEYBOARD_EMOJI_ACTIVATED_MSG = "🔣 Емодзі-клавіатуру активовано!"
    KEYBOARD_ERROR_APPLYING_MSG = "Помилка застосування налаштування клавіатури {setting}: {error}"

    # Format command messages
    FORMAT_ALWAYS_ASK_SET_MSG = "✅ Формат встановлено: Завжди питати. Вам буде запропоновано вибрати якість щоразу під час надсилання URL."
    FORMAT_ALWAYS_ASK_CONFIRM_MSG = "✅ Формат встановлено: Завжди питати. Тепер вам буде запропоновано вибрати якість щоразу під час надсилання URL."
    FORMAT_BEST_UPDATED_MSG = "✅ Формат оновлено до найкращої якості (пріоритет AVC+MP4):\n{format}"
    FORMAT_ID_UPDATED_MSG = "✅ Формат оновлено до ID {id}:\n{format}\n\n💡 <b>Примітка:</b> Якщо це лише аудіоформат, його буде завантажено як MP3-аудіофайл."
    FORMAT_ID_AUDIO_UPDATED_MSG = "✅ Формат оновлено до ID {id} (лише аудіо):\n{format}\n\n💡 Його буде завантажено як MP3-аудіофайл."
    FORMAT_QUALITY_UPDATED_MSG = "✅ Формат оновлено до якості {quality}:\n{format}"
    FORMAT_CUSTOM_UPDATED_MSG = "✅ Формат оновлено до:\n{format}"
    FORMAT_MENU_MSG = (
        "Виберіть опцію формату або надішліть власний, використовуючи:\n"
        "• <code>/format &lt;format_string&gt;</code> - власний формат\n"
        "• <code>/format 720</code> - якість 720p\n"
        "• <code>/format 4k</code> - якість 4K\n"
        "• <code>/format 8k</code> - якість 8K\n"
        "• <code>/format id 401</code> - конкретний ID формату\n"
        "• <code>/format ask</code> - завжди показувати меню\n"
        "• <code>/format best</code> - bv+ba/найкраща якість"
    )
    FORMAT_CUSTOM_HINT_MSG = (
        "Щоб використати власний формат, надішліть команду в такому вигляді:\n\n"
        "<code>/format bestvideo+bestaudio/best</code>\n\n"
        "Замініть <code>bestvideo+bestaudio/best</code> на бажаний рядок формату."
    )
    FORMAT_RESOLUTION_MENU_MSG = "Виберіть бажану роздільну здатність і кодек:"
    FORMAT_ALWAYS_ASK_CONFIRM_MSG = "✅ Формат встановлено: Завжди питати. Тепер вам буде запропоновано вибрати якість щоразу під час надсилання URL."
    FORMAT_UPDATED_MSG = "✅ Формат оновлено до:\n{format}"
    FORMAT_SAVED_MSG = "✅ Формат збережено."
    FORMAT_CHOICE_UPDATED_MSG = "✅ Вибір формату оновлено."
    FORMAT_CUSTOM_MENU_CLOSED_MSG = "Меню власного формату закрито"
    FORMAT_CODEC_SET_MSG = "✅ Кодек встановлено в {codec}"

    # Cookies command messages
    COOKIES_BROWSER_CHOICE_UPDATED_MSG = "✅ Вибір браузера оновлено."

    # Clean command messages

    # Admin command messages
    ADMIN_ACCESS_DENIED_MSG = "❌ Доступ заборонено. Лише для адміністраторів."
    ACCESS_DENIED_ADMIN = "❌ Доступ заборонено. Лише для адміністраторів."
    WELCOME_MASTER = "Ласкаво просимо, Майстре 🥷"
    DOWNLOAD_ERROR_GENERIC = "❌ Вибачте... Під час завантаження сталася помилка."
    SIZE_LIMIT_EXCEEDED = "❌ Розмір файлу перевищує ліміт {max_size_gb} ГБ. Будь ласка, виберіть менший файл у допустимих межах."
    ADMIN_SCRIPT_NOT_FOUND_MSG = "❌ Скрипт не знайдено: {script_path}"
    ADMIN_DOWNLOADING_MSG = "⏳ Завантаження свіжого дампу Firebase за допомогою {script_path} ..."
    ADMIN_CACHE_RELOADED_MSG = "✅ Кеш Firebase успішно перезавантажено!"
    ADMIN_CACHE_FAILED_MSG = "❌ Не вдалося перезавантажити кеш Firebase. Перевірте, чи існує {cache_file}."
    ADMIN_ERROR_RELOADING_MSG = "❌ Помилка перезавантаження кешу: {error}"
    ADMIN_ERROR_SCRIPT_MSG = "❌ Помилка виконання {script_path}:\n{stdout}\n{stderr}"
    ADMIN_PROMO_SENT_MSG = "<b>✅ Промоповідомлення надіслано всім іншим користувачам</b>"
    ADMIN_CANNOT_SEND_PROMO_MSG = "<b>❌ Не вдалося надіслати промоповідомлення. Спробуйте відповісти на повідомлення\nАбо сталася помилка</b>"
    ADMIN_USER_NO_DOWNLOADS_MSG = "<b>❌ Користувач ще нічого не завантажував...</b> Немає в логах"
    ADMIN_INVALID_COMMAND_MSG = "❌ Неправильна команда"
    ADMIN_NO_DATA_FOUND_MSG = f"❌ Даних не знайдено в кеші для <code>{{path}}</code>"
    CHANNEL_GUARD_PENDING_EMPTY_MSG = "🛡️ Черга порожня — жоден підписник ще не покинув канал."
    CHANNEL_GUARD_PENDING_HEADER_MSG = "🛡️ <b>Черга на бан</b>\nУсього в очікуванні: {total}"
    CHANNEL_GUARD_PENDING_ROW_MSG = "• <code>{user_id}</code> — {name} @{username} (вийшов: {last_left})"
    CHANNEL_GUARD_PENDING_MORE_MSG = "… і ще {extra} користувачів."
    CHANNEL_GUARD_PENDING_FOOTER_MSG = "Команди: /block_user all • /block_user auto • /block_user 10s"
    CHANNEL_GUARD_BLOCKED_ALL_MSG = "✅ Заблоковано користувачів із черги: {count}"
    CHANNEL_GUARD_AUTO_ENABLED_MSG = "⚙️ Автоблокування увімкнено: нові виходи блокуватимуться одразу."
    CHANNEL_GUARD_AUTO_DISABLED_MSG = "⏸ Автоблокування вимкнено."
    CHANNEL_GUARD_AUTO_INTERVAL_SET_MSG = "⏱ Автоблокування за вікном встановлено на кожні {interval}."
    CHANNEL_GUARD_ACTIVITY_FILE_CAPTION_MSG = "🗂 Журнал дій каналу за останні {hours} год. (2 дні)."
    CHANNEL_GUARD_ACTIVITY_SUMMARY_MSG = "📝 За останні {hours} год. (2 дні): приєдналося {joined}, вийшло {left}."
    CHANNEL_GUARD_ACTIVITY_EMPTY_MSG = "ℹ️ Немає дій за останні {hours} год. (2 дні)."
    CHANNEL_GUARD_ACTIVITY_TOTALS_LINE_MSG = "Разом: 🟢 {joined} приєдналися, 🔴 {left} вийшли."
    CHANNEL_GUARD_NO_ACCESS_MSG = "❌ Немає доступу до журналу дій каналу. Боти не можуть читати admin logs. Вкажіть CHANNEL_GUARD_SESSION_STRING у конфігу із сесією користувача, щоб отримати доступ до цієї функції."
    BAN_TIME_USAGE_MSG = "❌ Використання: {command} <10s|6m|5h|4d|3w|2M|1y>"
    BAN_TIME_INTERVAL_INVALID_MSG = "❌ Вкажіть інтервал у форматі 10s, 6m, 5h, 4d, 3w, 2M або 1y."
    BAN_TIME_SET_MSG = "🕒 Період перевірки логів каналу встановлено на {interval}."
    BAN_TIME_REPORT_MSG = (
        "🛡️ Звіт перевірки каналу\n"
        "Час запуску: {run_ts}\n"
        "Інтервал: {interval}\n"
        "Нових виходів: {new_leavers}\n"
        "Автобанів: {auto_banned}\n"
        "У черзі: {pending}\n"
        "Останній event_id: {last_event_id}"
    )
    ADMIN_BLOCK_USER_USAGE_MSG = "❌ Використання: /block_user <user_id>"
    ADMIN_CANNOT_DELETE_ADMIN_MSG = "🚫 Адміністратор не може видалити адміністратора"
    ADMIN_USER_BLOCKED_MSG = "Користувача заблоковано 🔒❌\n \nID: <code>{user_id}</code>\nДата блокування: {date}"
    ADMIN_USER_ALREADY_BLOCKED_MSG = "<code>{user_id}</code> вже заблоковано ❌😐"
    ADMIN_NOT_ADMIN_MSG = "🚫 Вибачте! Ви не адміністратор"
    ADMIN_UNBLOCK_USER_USAGE_MSG = "❌ Використання: /unblock_user <user_id>"
    ADMIN_USER_UNBLOCKED_MSG = "Користувача розблоковано 🔓✅\n \nID: <code>{user_id}</code>\nДата розблокування: {date}"
    ADMIN_USER_ALREADY_UNBLOCKED_MSG = "<code>{user_id}</code> вже розблоковано ✅😐"
    ADMIN_UNBLOCK_ALL_DONE_MSG = "✅ Розблоковано користувачів: {count}\n⏱ Дата операції: {date}"
    ADMIN_BOT_RUNNING_TIME_MSG = "⏳ <i>Час роботи бота -</i> <b>{time}</b>"
    ADMIN_UNCACHE_USAGE_MSG = "❌ Будь ласка, вкажіть URL для очищення кешу.\nВикористання: <code>/uncache &lt;URL&gt;</code>"
    ADMIN_UNCACHE_INVALID_URL_MSG = "❌ Будь ласка, вкажіть дійсний URL.\nВикористання: <code>/uncache &lt;URL&gt;</code>"
    ADMIN_CACHE_CLEARED_MSG = "✅ Кеш успішно очищено для URL:\n<code>{url}</code>"
    ADMIN_NO_CACHE_FOUND_MSG = "ℹ️ Для цього посилання кеш не знайдено."
    ADMIN_ERROR_CLEARING_CACHE_MSG = "❌ Помилка очищення кешу: {error}"
    ADMIN_ACCESS_DENIED_MSG = "❌ Доступ заборонено. Лише для адміністраторів."
    ADMIN_UPDATE_PORN_RUNNING_MSG = "⏳ Запуск скрипта оновлення списку порно: {script_path}"
    ADMIN_SCRIPT_COMPLETED_MSG = "✅ Скрипт успішно завершено!"
    ADMIN_SCRIPT_COMPLETED_WITH_OUTPUT_MSG = "✅ Скрипт успішно завершено!\n\nВивід:\n<code>{output}</code>"
    ADMIN_SCRIPT_FAILED_MSG = "❌ Скрипт завершився з кодом повернення {returncode}:\n<code>{error}</code>"
    ADMIN_ERROR_RUNNING_SCRIPT_MSG = "❌ Помилка виконання скрипта: {error}"
    ADMIN_RELOADING_PORN_MSG = "⏳ Перезавантаження кешів порно та доменів..."
    ADMIN_PORN_CACHES_RELOADED_MSG = (
        "✅ Кеші порно успішно перезавантажено!\n\n"
        "📊 Поточний стан кешу:\n"
        "• Порнодомени: {porn_domains}\n"
        "• Порно ключові слова: {porn_keywords}\n"
        "• Підтримувані сайти: {supported_sites}\n"
        "• БІЛИЙ СПИСОК: {whitelist}\n"
        "• СІРИЙ СПИСОК: {greylist}\n"
        "• ЧОРНИЙ СПИСОК: {black_list}\n"
        "• БІЛІ КЛЮЧОВІ СЛОВА: {white_keywords}\n"
        "• ПРОКСІ ДОМЕНИ: {proxy_domains}\n"
        "• ПРОКСІ_2_ДОМЕНИ: {proxy_2_domains}\n"
        "• ОЧИЩЕННЯ_ЗАПИТУ: {clean_query}\n"
        "• ДОМЕНИ_БЕЗ_COOKIE: {no_cookie_domains}"
    )
    ADMIN_ERROR_RELOADING_PORN_MSG = "❌ Помилка перезавантаження кешу порно: {error}"
    ADMIN_CHECK_PORN_USAGE_MSG = "❌ Будь ласка, вкажіть URL для перевірки.\nВикористання: <code>/check_porn &lt;URL&gt;</code>"
    ADMIN_CHECK_PORN_INVALID_URL_MSG = "❌ Будь ласка, вкажіть дійсний URL.\nВикористання: <code>/check_porn &lt;URL&gt;</code>"
    ADMIN_CHECKING_URL_MSG = "🔍 Перевірка URL на NSFW-контент...\n<code>{url}</code>"
    ADMIN_PORN_CHECK_RESULT_MSG = (
        "{status_icon} <b>Результат перевірки на порно</b>\n\n"
        "<b>URL:</b> <code>{url}</code>\n"
        "<b>Статус:</b> <b>{status_text}</b>\n\n"
        "<b>Пояснення:</b>\n{explanation}"
    )
    ADMIN_ERROR_CHECKING_URL_MSG = "❌ Помилка перевірки URL: {error}"

    # Clean command messages
    CLEAN_COOKIES_CLEANED_MSG = "Cookies очищено."
    CLEAN_LOGS_CLEANED_MSG = "Логи очищено."
    CLEAN_TAGS_CLEANED_MSG = "Теги очищено."
    CLEAN_FORMAT_CLEANED_MSG = "Формат очищено."
    CLEAN_SPLIT_CLEANED_MSG = "Розділення очищено."
    CLEAN_MEDIAINFO_CLEANED_MSG = "MediaInfo очищено."
    CLEAN_SUBS_CLEANED_MSG = "Налаштування субтитрів очищено."
    CLEAN_KEYBOARD_CLEANED_MSG = "Налаштування клавіатури очищено."
    CLEAN_ARGS_CLEANED_MSG = "Налаштування аргументів очищено."
    CLEAN_NSFW_CLEANED_MSG = "Налаштування NSFW очищено."
    CLEAN_PROXY_CLEANED_MSG = "Налаштування проксі очищено."
    CLEAN_FLOOD_WAIT_CLEANED_MSG = "Налаштування флуд-ліміту очищено."
    CLEAN_ALL_CLEANED_MSG = "Усі файли очищено."
    CLEAN_COOKIES_MENU_TITLE_MSG = "<b>🍪 COOKIES</b>\n\nВиберіть дію:"

    # Cookies command messages
    COOKIES_FILE_SAVED_MSG = "✅ Файл cookie збережено"
    COOKIES_SKIPPED_VALIDATION_MSG = "✅ Валідацію пропущено для не-YouTube cookies"
    COOKIES_INCORRECT_FORMAT_MSG = "⚠️ Файл cookie існує, але має неправильний формат"
    COOKIES_FILE_NOT_FOUND_MSG = "❌ Файл cookie не знайдено."
    COOKIES_YOUTUBE_TEST_START_MSG = "🔄 Запуск тесту YouTube cookies...\n\nБудь ласка, зачекайте, поки я перевірю ваші cookies."
    COOKIES_YOUTUBE_WORKING_MSG = "✅ Ваші наявні YouTube cookies працюють правильно!\n\nЗавантажувати нові не потрібно."
    COOKIES_YOUTUBE_EXPIRED_MSG = "❌ Ваші наявні YouTube cookies прострочені або недійсні.\n\n🔄 Завантаження нових cookies..."
    COOKIES_SOURCE_NOT_CONFIGURED_MSG = "❌ Джерело cookie {service} не налаштовано!"
    COOKIES_SOURCE_MUST_BE_TXT_MSG = "❌ Джерело cookie {service} має бути .txt файлом!"

    # Image command messages
    IMG_RANGE_LIMIT_EXCEEDED_MSG = "❗️ Перевищено ліміт діапазону: запитано {range_count} файлів (максимум {max_img_files}).\n\nВикористайте одну з цих команд, щоб завантажити максимально доступну кількість файлів:\n\n<code>/img {start_range}-{end_range} {url}</code>\n\n<code>/img {suggested_command_url_format}</code>"
    COMMAND_IMAGE_HELP_CLOSE_BUTTON_MSG = "🔚Закрити"
    COMMAND_IMAGE_MEDIA_LIMIT_EXCEEDED_MSG = "❗️ Перевищено ліміт медіа: запитано {count} файлів (максимум {max_count}).\n\nВикористайте одну з цих команд, щоб завантажити максимально доступну кількість файлів:\n\n<code>/img {start_range}-{end_range} {url}</code>\n\n<code>/img {suggested_command_url_format}</code>"
    IMG_FOUND_MEDIA_ITEMS_MSG = "📊 За посиланням знайдено <b>{count}</b> медіафайлів"
    IMG_SELECT_DOWNLOAD_RANGE_MSG = "Виберіть діапазон завантаження:"

    # Args command parameter descriptions
    ARGS_IMPERSONATE_DESC_MSG = "Імітація браузера"
    ARGS_REFERER_DESC_MSG = "Заголовок Referer"
    ARGS_USER_AGENT_DESC_MSG = "Заголовок User-Agent"
    ARGS_GEO_BYPASS_DESC_MSG = "Обхід географічних обмежень"
    ARGS_CHECK_CERTIFICATE_DESC_MSG = "Перевірка SSL-сертифіката"
    ARGS_LIVE_FROM_START_DESC_MSG = "Завантажувати прямі трансляції з початку"
    ARGS_NO_LIVE_FROM_START_DESC_MSG = "Не завантажувати прямі трансляції з початку"
    ARGS_HLS_USE_MPEGTS_DESC_MSG = "Використовувати контейнер MPEG-TS для HLS-відео"
    ARGS_NO_PLAYLIST_DESC_MSG = "Завантажувати лише одне відео, не плейлист"
    ARGS_NO_PART_DESC_MSG = "Не використовувати .part файли"
    ARGS_NO_CONTINUE_DESC_MSG = "Не відновлювати часткові завантаження"
    ARGS_AUDIO_FORMAT_DESC_MSG = "Формат аудіо для вилучення"
    ARGS_EMBED_METADATA_DESC_MSG = "Вбудовувати метадані у відеофайл"
    ARGS_EMBED_THUMBNAIL_DESC_MSG = "Вбудовувати прев'ю у відеофайл"
    ARGS_WRITE_THUMBNAIL_DESC_MSG = "Записувати прев'ю у файл"
    ARGS_CONCURRENT_FRAGMENTS_DESC_MSG = "Кількість одночасних фрагментів для завантаження"
    ARGS_FORCE_IPV4_DESC_MSG = "Примусові IPv4 з'єднання"
    ARGS_FORCE_IPV6_DESC_MSG = "Примусові IPv6 з'єднання"
    ARGS_XFF_DESC_MSG = "Стратегія заголовка X-Forwarded-For"
    ARGS_HTTP_CHUNK_SIZE_DESC_MSG = "Розмір HTTP чанка (байти)"
    ARGS_SLEEP_SUBTITLES_DESC_MSG = "Затримка перед завантаженням субтитрів (секунди)"
    ARGS_LEGACY_SERVER_CONNECT_DESC_MSG = "Дозволити застарілі серверні з'єднання"
    ARGS_NO_CHECK_CERTIFICATES_DESC_MSG = "Вимкнути перевірку HTTPS сертифіката"
    ARGS_USERNAME_DESC_MSG = "Ім'я користувача акаунта"
    ARGS_PASSWORD_DESC_MSG = "Пароль акаунта"
    ARGS_TWOFACTOR_DESC_MSG = "Код двофакторної автентифікації"
    ARGS_IGNORE_ERRORS_DESC_MSG = "Ігнорувати помилки завантаження та продовжувати"
    ARGS_MIN_FILESIZE_DESC_MSG = "Мінімальний розмір файлу (МБ)"
    ARGS_MAX_FILESIZE_DESC_MSG = "Максимальний розмір файлу (МБ)"
    ARGS_PLAYLIST_ITEMS_DESC_MSG = "Елементи плейлиста для завантаження (наприклад, 1,3,5 або 1-5)"
    ARGS_DATE_DESC_MSG = "Завантажувати відео, опубліковані в цю дату (YYYYMMDD)"
    ARGS_DATEBEFORE_DESC_MSG = "Завантажувати відео, опубліковані до цієї дати (YYYYMMDD)"
    ARGS_DATEAFTER_DESC_MSG = "Завантажувати відео, опубліковані після цієї дати (YYYYMMDD)"
    ARGS_HTTP_HEADERS_DESC_MSG = "Користувацькі HTTP заголовки (JSON)"
    ARGS_SLEEP_INTERVAL_DESC_MSG = "Інтервал затримки між запитами (секунди)"
    ARGS_MAX_SLEEP_INTERVAL_DESC_MSG = "Максимальний інтервал затримки (секунди)"
    ARGS_RETRIES_DESC_MSG = "Кількість повторних спроб"
    ARGS_VIDEO_FORMAT_DESC_MSG = "Формат відеоконтейнера"
    ARGS_MERGE_OUTPUT_FORMAT_DESC_MSG = "Формат вихідного контейнера для об'єднання"
    ARGS_SEND_AS_FILE_DESC_MSG = "Надсилати всі медіа як документ замість медіа"
    
    # Args command short descriptions
    ARGS_IMPERSONATE_SHORT_MSG = "Імітація"
    ARGS_REFERER_SHORT_MSG = "Referer"
    ARGS_GEO_BYPASS_SHORT_MSG = "Гео Обхід"
    ARGS_CHECK_CERTIFICATE_SHORT_MSG = "Перевірка Сертифіката"
    ARGS_LIVE_FROM_START_SHORT_MSG = "Пряма з Початку"
    ARGS_NO_LIVE_FROM_START_SHORT_MSG = "Без Прямої з Початку"
    ARGS_USER_AGENT_SHORT_MSG = "User Agent"
    ARGS_HLS_USE_MPEGTS_SHORT_MSG = "HLS MPEG-TS"
    ARGS_NO_PLAYLIST_SHORT_MSG = "Без Плейлиста"
    ARGS_NO_PART_SHORT_MSG = "Без Частин"
    ARGS_NO_CONTINUE_SHORT_MSG = "Без Продовження"
    ARGS_AUDIO_FORMAT_SHORT_MSG = "Формат Аудіо"
    ARGS_EMBED_METADATA_SHORT_MSG = "Вбудувати Мета"
    ARGS_EMBED_THUMBNAIL_SHORT_MSG = "Вбудувати Прев'ю"
    ARGS_WRITE_THUMBNAIL_SHORT_MSG = "Записати Прев'ю"
    ARGS_CONCURRENT_FRAGMENTS_SHORT_MSG = "Одночасно"
    ARGS_FORCE_IPV4_SHORT_MSG = "Примусовий IPv4"
    ARGS_FORCE_IPV6_SHORT_MSG = "Примусовий IPv6"
    ARGS_XFF_SHORT_MSG = "XFF Заголовок"
    ARGS_HTTP_CHUNK_SIZE_SHORT_MSG = "Розмір Чанка"
    ARGS_SLEEP_SUBTITLES_SHORT_MSG = "Затримка Субтитрів"
    ARGS_LEGACY_SERVER_CONNECT_SHORT_MSG = "Застаріле З'єднання"
    ARGS_NO_CHECK_CERTIFICATES_SHORT_MSG = "Без Перевірки Сертифіката"
    ARGS_USERNAME_SHORT_MSG = "Ім'я Користувача"
    ARGS_PASSWORD_SHORT_MSG = "Пароль"
    ARGS_TWOFACTOR_SHORT_MSG = "2FA"
    ARGS_IGNORE_ERRORS_SHORT_MSG = "Ігнорувати Помилки"
    ARGS_MIN_FILESIZE_SHORT_MSG = "Мін Розмір"
    ARGS_MAX_FILESIZE_SHORT_MSG = "Макс Розмір"
    ARGS_PLAYLIST_ITEMS_SHORT_MSG = "Елементи Плейлиста"
    ARGS_DATE_SHORT_MSG = "Дата"
    ARGS_DATEBEFORE_SHORT_MSG = "Дата До"
    ARGS_DATEAFTER_SHORT_MSG = "Дата Після"
    ARGS_HTTP_HEADERS_SHORT_MSG = "HTTP Заголовки"
    ARGS_SLEEP_INTERVAL_SHORT_MSG = "Інтервал Затримки"
    ARGS_MAX_SLEEP_INTERVAL_SHORT_MSG = "Макс Затримка"
    ARGS_VIDEO_FORMAT_SHORT_MSG = "Формат Відео"
    ARGS_MERGE_OUTPUT_FORMAT_SHORT_MSG = "Формат Об'єднання"
    ARGS_SEND_AS_FILE_SHORT_MSG = "Надсилати як Файл"
    
    # Additional cookies command messages
    COOKIES_FILE_TOO_LARGE_MSG = "❌ Файл занадто великий. Максимальний розмір 100 КБ."
    COOKIES_INVALID_FORMAT_MSG = "❌ Дозволені лише файли формату .txt."
    COOKIES_INVALID_COOKIE_MSG = "❌ Файл не схожий на cookie.txt (немає рядка '# Netscape HTTP Cookie File')."
    COOKIES_ERROR_READING_MSG = "❌ Помилка читання файлу: {error}"
    COOKIES_FILE_EXISTS_MSG = "✅ Файл cookie існує і має правильний формат"
    COOKIES_FILE_TOO_LARGE_DOWNLOAD_MSG = "❌ Файл cookie {service} занадто великий! Макс 100КБ, отримано {size}КБ."
    COOKIES_FILE_DOWNLOADED_MSG = "<b>✅ Файл cookie {service} завантажено та збережено як cookie.txt у вашій папці.</b>"
    COOKIES_SOURCE_UNAVAILABLE_MSG = "❌ Джерело cookie {service} недоступне (статус {status}). Спробуйте пізніше."
    COOKIES_ERROR_DOWNLOADING_MSG = "❌ Помилка завантаження файлу cookie {service}. Спробуйте пізніше."
    COOKIES_USER_PROVIDED_MSG = "<b>✅ Користувач надав новий файл cookie.</b>"
    COOKIES_SUCCESSFULLY_UPDATED_MSG = "<b>✅ Cookie успішно оновлено:</b>\n<code>{final_cookie}</code>"
    COOKIES_NOT_VALID_MSG = "<b>❌ Недійсний cookie.</b>"
    COOKIES_YOUTUBE_SOURCES_NOT_CONFIGURED_MSG = "❌ Джерела YouTube cookie не налаштовані!"
    COOKIES_DOWNLOADING_YOUTUBE_MSG = "🔄 Завантаження та перевірка YouTube cookies...\n\nСпроба {attempt} з {total}"
    
    # Additional admin command messages
    ADMIN_ACCESS_DENIED_AUTO_DELETE_MSG = "❌ Доступ заборонено. Лише для адміністраторів."
    ADMIN_USER_LOGS_TOTAL_MSG = "Усього: <b>{total}</b>\n<b>{user_id}</b> - логи (Останні 10):\n\n{format_str}"
    
    # Additional keyboard command messages
    KEYBOARD_ACTIVATED_MSG = "🎹 клавіатуру активовано!"
    
    # Additional subtitles command messages
    SUBS_LANGUAGE_SET_MSG = "✅ Мову субтитрів встановлено: {flag} {name}"
    SUBS_LANGUAGE_AUTO_SET_MSG = "✅ Мову субтитрів встановлено: {flag} {name} з увімкненим AUTO/TRANS."
    SUBS_LANGUAGE_MENU_CLOSED_MSG = "Меню мови субтитрів закрито."
    SUBS_DOWNLOADING_MSG = "💬 Завантаження субтитрів..."
    
    # Additional admin command messages
    ADMIN_RELOADING_CACHE_MSG = "🔄 Перезавантаження кешу Firebase у пам'ять..."
    
    # Additional cookies command messages
    COOKIES_NO_BROWSERS_NO_URL_MSG = "❌ COOKIE_URL не налаштовано. Використайте /cookie або надішліть cookie.txt."
    COOKIES_DOWNLOADING_FROM_URL_MSG = "📥 Завантаження cookies з віддаленого URL..."
    COOKIE_FALLBACK_URL_NOT_TXT_MSG = "❌ Резервний COOKIE_URL має вказувати на .txt файл."
    COOKIE_FALLBACK_TOO_LARGE_MSG = "❌ Резервний файл cookie занадто великий (>100КБ)."
    COOKIE_YT_FALLBACK_SAVED_MSG = "✅ Файл YouTube cookie завантажено через резервне джерело та збережено як cookie.txt"
    COOKIE_FALLBACK_UNAVAILABLE_MSG = "❌ Резервне джерело cookie недоступне (статус {status}). Спробуйте /cookie або надішліть cookie.txt."
    COOKIE_FALLBACK_ERROR_MSG = "❌ Помилка завантаження резервного cookie. Спробуйте /cookie або надішліть cookie.txt."
    COOKIE_FALLBACK_UNEXPECTED_MSG = "❌ Неочікувана помилка під час завантаження резервного cookie."
    COOKIES_BROWSER_NOT_INSTALLED_MSG = "⚠️ Браузер {browser} не встановлено."
    COOKIES_SAVED_USING_BROWSER_MSG = "✅ Cookies збережено за допомогою браузера: {browser}"
    COOKIES_FAILED_TO_SAVE_MSG = "❌ Не вдалося зберегти cookies: {error}"
    COOKIES_YOUTUBE_WORKING_PROPERLY_MSG = "✅ YouTube cookies працюють правильно"
    COOKIES_YOUTUBE_EXPIRED_INVALID_MSG = "❌ YouTube cookies прострочені або недійсні\n\nВикористайте /cookie, щоб отримати нові cookies"
    
    # Additional format command messages
    FORMAT_MENU_ADDITIONAL_MSG = "• <code>/format &lt;format_string&gt;</code> - користувацький формат\n• <code>/format 720</code> - якість 720p\n• <code>/format 4k</code> - якість 4K"
    
    # Callback answer messages
    FORMAT_HINT_SENT_MSG = "Підказку надіслано."
    FORMAT_MKV_TOGGLE_MSG = "MKV тепер {status}"
    COOKIES_NO_REMOTE_URL_MSG = "❌ Віддалений URL не налаштовано"
    COOKIES_INVALID_FILE_FORMAT_MSG = "❌ Неправильний формат файлу"
    COOKIES_FILE_TOO_LARGE_CALLBACK_MSG = "❌ Файл занадто великий"
    COOKIES_DOWNLOADED_SUCCESSFULLY_MSG = "✅ Cookies успішно завантажено"
    COOKIES_SERVER_ERROR_MSG = "❌ Помилка сервера {status}"
    COOKIES_DOWNLOAD_FAILED_MSG = "❌ Завантаження не вдалося"
    COOKIES_UNEXPECTED_ERROR_MSG = "❌ Неочікувана помилка"
    COOKIES_BROWSER_NOT_INSTALLED_CALLBACK_MSG = "⚠️ Браузер не встановлено."
    COOKIES_MENU_CLOSED_MSG = "Меню закрито."
    COOKIES_HINT_CLOSED_MSG = "Підказку cookie закрито."
    IMG_HELP_CLOSED_MSG = "Довідку закрито."
    SUBS_LANGUAGE_UPDATED_MSG = "Налаштування мови субтитрів оновлено."
    SUBS_MENU_CLOSED_MSG = "Меню мови субтитрів закрито."
    KEYBOARD_SET_TO_MSG = "Клавіатуру встановлено в {setting}"
    KEYBOARD_ERROR_PROCESSING_MSG = "Помилка обробки налаштування"
    MEDIAINFO_ENABLED_CALLBACK_MSG = "MediaInfo увімкнено."
    MEDIAINFO_DISABLED_CALLBACK_MSG = "MediaInfo вимкнено."
    NSFW_BLUR_DISABLED_CALLBACK_MSG = "Розмиття NSFW вимкнено."
    NSFW_BLUR_ENABLED_CALLBACK_MSG = "Розмиття NSFW увімкнено."
    SETTINGS_MENU_CLOSED_MSG = "Меню закрито."
    SETTINGS_FLOOD_WAIT_ACTIVE_MSG = "Активний флуд-ліміт. Спробуйте пізніше."
    OTHER_HELP_CLOSED_MSG = "Довідку закрито."
    OTHER_LOGS_MESSAGE_CLOSED_MSG = "Повідомлення з логами закрито."
    
    # Additional split command messages
    SPLIT_MENU_CLOSED_MSG = "Меню закрито."
    SPLIT_INVALID_SIZE_CALLBACK_MSG = "Неправильний розмір."
    
    # Additional error messages
    MEDIAINFO_ERROR_SENDING_MSG = "❌ Помилка надсилання MediaInfo: {error}"
    LINK_ERROR_OCCURRED_MSG = "❌ Сталася помилка: {error}"
    
    # Additional document caption messages
    MEDIAINFO_DOCUMENT_CAPTION_MSG = "<blockquote>📊 MediaInfo</blockquote>"
    ADMIN_USER_LOGS_CAPTION_MSG = "{user_id} - усі логи"
    ADMIN_BOT_DATA_CAPTION_MSG = "{bot_name} - усі {path}"
    
    # Additional cookies command messages (missing ones)
    DOWNLOAD_FROM_URL_BUTTON_MSG = "📥 Завантажити cookie з URL"
    BROWSER_OPEN_BUTTON_MSG = "🌐 Відкрити браузер"
    SELECT_BROWSER_MSG = "Оберіть браузер для завантаження cookies:"
    SELECT_BROWSER_NO_BROWSERS_MSG = "У цій системі браузери не знайдено. Ви можете завантажити cookies з віддаленого URL або відстежувати статус браузера:"
    BROWSER_MONITOR_HINT_MSG = "🌐 <b>Відкрити браузер</b> - для моніторингу статусу браузера в міні-застосунку"
    COOKIES_FAILED_RUN_CHECK_MSG = "❌ Не вдалося виконати /check_cookie"
    COOKIES_FLOOD_LIMIT_MSG = "⏳ Ліміт флуду. Спробуйте пізніше."
    COOKIES_FAILED_OPEN_BROWSER_MSG = "❌ Не вдалося відкрити меню cookie браузера"
    COOKIES_SAVE_AS_HINT_CLOSED_MSG = "Підказку 'Зберегти як cookie' закрито."
    
    # Link command messages
    LINK_USAGE_MSG = "🔗 <b>Використання:</b>\n<code>/link [якість] URL</code>\n\n<b>Приклади:</b>\n<blockquote>• /link https://youtube.com/watch?v=... - найкраща якість\n• /link 720 https://youtube.com/watch?v=... - 720p або нижче\n• /link 720p https://youtube.com/watch?v=... - те саме\n• /link 4k https://youtube.com/watch?v=... - 4K або нижче\n• /link 8k https://youtube.com/watch?v=... - 8K або нижче</blockquote>\n\n<b>Якість:</b> від 1 до 10000 (наприклад, 144, 240, 720, 1080)"
    
    # Additional format command messages
    FORMAT_8K_QUALITY_MSG = "• <code>/format 8k</code> - якість 8K"
    
    # Additional link command messages
    LINK_DIRECT_LINK_OBTAINED_MSG = "🔗 <b>Пряме посилання отримано</b>\n\n"
    LINK_FORMAT_INFO_MSG = "🎛 <b>Формат:</b> <code>{format_spec}</code>\n\n"
    LINK_AUDIO_STREAM_MSG = "🎵 <b>Аудіопотік:</b>\n<blockquote expandable><a href=\"{audio_url}\">{audio_url}</a></blockquote>\n\n"
    LINK_FAILED_GET_STREAMS_MSG = "❌ Не вдалося отримати посилання на потоки"
    LINK_ERROR_GETTING_MSG = "❌ <b>Помилка отримання посилання:</b>\n{error_msg}"
    
    # Additional cookies command messages (more)
    COOKIES_INVALID_YOUTUBE_INDEX_MSG = "❌ Неправильний індекс YouTube cookie: {selected_index}. Доступний діапазон 1-{total_urls}"
    COOKIES_DOWNLOADING_CHECKING_MSG = "🔄 Завантаження та перевірка YouTube cookies...\n\nСпроба {attempt} з {total}"
    COOKIES_DOWNLOADING_TESTING_MSG = "🔄 Завантаження та перевірка YouTube cookies...\n\nСпроба {attempt} з {total}\n🔍 Тестування cookies..."
    COOKIES_SUCCESS_VALIDATED_MSG = "✅ YouTube cookies успішно завантажено та перевірено!\n\nВикористано джерело {source} з {total}"
    COOKIES_ALL_EXPIRED_MSG = "❌ Усі YouTube cookies прострочені або недоступні!\n\nЗверніться до адміністратора бота для їх заміни."
    COOKIES_YOUTUBE_RETRY_LIMIT_EXCEEDED_MSG = "⚠️ Перевищено ліміт спроб перебору YouTube cookies!\n\n🔢 Максимум: {limit} спроб на годину\n⏰ Спробуйте пізніше"
    
    # Additional other command messages
    OTHER_TAG_ERROR_MSG = "❌ Тег #{wrong} містить заборонені символи. Дозволені лише літери, цифри та _.\nБудь ласка, використовуйте: {example}"
    
    # Additional subtitles command messages
    SUBS_INVALID_ARGUMENT_MSG = "❌ **Неправильний аргумент!**\n\n"
    SUBS_LANGUAGE_SET_STATUS_MSG = "✅ Мову субтитрів встановлено: {flag} {name}"
    
    # Additional subtitles command messages (more)
    SUBS_EXAMPLE_AUTO_MSG = "Приклад: `/subs en auto`"
    
    # Additional subtitles command messages (more more)
    SUBS_SELECTED_LANGUAGE_MSG = "{flag} Обрана мова: {name}{auto_text}"
    SUBS_ALWAYS_ASK_TOGGLE_MSG = "✅ Режим 'Завжди питати' {status}"
    
    # Additional subtitles menu messages
    SUBS_DISABLED_STATUS_MSG = "🚫 Субтитри вимкнено"
    SUBS_SETTINGS_MENU_MSG = "<b>💬 Налаштування субтитрів</b>\n\n{status_text}\n\nОберіть мову субтитрів:\n\n"
    SUBS_SETTINGS_ADDITIONAL_MSG = "• <code>/subs off</code> - вимкнути субтитри\n"
    SUBS_AUTO_MENU_MSG = "<b>💬 Налаштування субтитрів</b>\n\n{status_text}\n\nОберіть мову субтитрів:"
    
    # Additional link command messages (more)
    LINK_TITLE_MSG = "📹 <b>Назва:</b> {title}\n"
    LINK_DURATION_MSG = "⏱ <b>Тривалість:</b> {duration} сек\n"
    LINK_VIDEO_STREAM_MSG = "🎬 <b>Відеопотік:</b>\n<blockquote expandable><a href=\"{video_url}\">{video_url}</a></blockquote>\n\n"
    
    # Additional subtitles limitation messages
    SUBS_LIMITATIONS_MSG = "- Максимальна якість 720p\n- Максимальна тривалість 1.5 години\n- Максимальний розмір відео 500мб</blockquote>\n\n"
    
    # Additional subtitles warning and command messages
    SUBS_WARNING_MSG = "<blockquote>❗️ПОПЕРЕДЖЕННЯ: через високе навантаження на CPU ця функція дуже повільна (майже в реальному часі) та обмежена:\n"
    SUBS_QUICK_COMMANDS_MSG = "<b>Швидкі команди:</b>\n"
    
    # Additional subtitles command description messages
    SUBS_DISABLE_COMMAND_MSG = "• `/subs off` - вимкнути субтитри\n"
    SUBS_ENABLE_ASK_MODE_MSG = "• `/subs on` - увімкнути режим 'Завжди питати'\n"
    SUBS_SET_LANGUAGE_MSG = "• `/subs ru` - встановити мову\n"
    SUBS_SET_LANGUAGE_AUTO_MSG = "• `/subs ru auto` - встановити мову з увімкненим AUTO/TRANS\n\n"
    SUBS_SET_LANGUAGE_CODE_MSG = "• <code>/subs on</code> - увімкнути режим 'Завжди питати'\n"
    SUBS_AUTO_SUBS_TEXT = " (авто-субтитри)"
    SUBS_AUTO_MODE_TOGGLE_MSG = "✅ Режим авто-субтитрів {status}"
    
    # Subtitles log messages
    SUBS_DISABLED_LOG_MSG = "Субтитри вимкнено через команду: {arg}"
    SUBS_ALWAYS_ASK_ENABLED_LOG_MSG = "Режим 'Завжди питати' для субтитрів увімкнено через команду: {arg}"
    SUBS_LANGUAGE_SET_LOG_MSG = "Мову субтитрів встановлено через команду: {arg}"
    SUBS_LANGUAGE_AUTO_SET_LOG_MSG = "Мову субтитрів + авто режим встановлено через команду: {arg} auto"
    SUBS_MENU_OPENED_LOG_MSG = "Користувач відкрив меню /subs."
    SUBS_LANGUAGE_SET_CALLBACK_LOG_MSG = "Користувач встановив мову субтитрів: {lang_code}"
    SUBS_AUTO_MODE_TOGGLED_LOG_MSG = "Користувач перемкнув режим AUTO/TRANS: {new_auto}"
    SUBS_ALWAYS_ASK_TOGGLED_LOG_MSG = "Користувач перемкнув режим 'Завжди питати': {new_always_ask}"
    
    # Cookies log messages
    COOKIES_BROWSER_REQUESTED_LOG_MSG = "Користувач запросив cookies з браузера."
    COOKIES_BROWSER_SELECTION_SENT_LOG_MSG = "Клавіатуру вибору браузера надіслано лише зі встановленими браузерами."
    COOKIES_BROWSER_SELECTION_CLOSED_LOG_MSG = "Вибір браузера закрито."
    COOKIES_FALLBACK_SUCCESS_LOG_MSG = "Резервний COOKIE_URL успішно використано (джерело приховано)"
    COOKIES_FALLBACK_FAILED_LOG_MSG = "Резервний COOKIE_URL не спрацював: статус={status} (приховано)"
    COOKIES_FALLBACK_UNEXPECTED_ERROR_LOG_MSG = "Резервний COOKIE_URL неочікувана помилка: {error_type}: {error}"
    COOKIES_BROWSER_NOT_INSTALLED_LOG_MSG = "Браузер {browser} не встановлено."
    COOKIES_SAVED_BROWSER_LOG_MSG = "Cookies збережено за допомогою браузера: {browser}"
    COOKIES_FILE_SAVED_USER_LOG_MSG = "Файл cookie збережено для користувача {user_id}."
    COOKIES_FILE_WORKING_LOG_MSG = "Файл cookie існує, має правильний формат, і YouTube cookies працюють."
    COOKIES_FILE_EXPIRED_LOG_MSG = "Файл cookie існує і має правильний формат, але YouTube cookies прострочені."
    COOKIES_FILE_CORRECT_FORMAT_LOG_MSG = "Файл cookie існує і має правильний формат."
    COOKIES_FILE_INCORRECT_FORMAT_LOG_MSG = "Файл cookie існує, але має неправильний формат."
    COOKIES_FILE_NOT_FOUND_LOG_MSG = "Файл cookie не знайдено."
    COOKIES_SERVICE_URL_EMPTY_LOG_MSG = "URL cookie {service} порожній для користувача {user_id}."
    COOKIES_SERVICE_URL_NOT_TXT_LOG_MSG = "URL cookie {service} не .txt (приховано)"
    COOKIES_SERVICE_FILE_TOO_LARGE_LOG_MSG = "Файл cookie {service} занадто великий: {size} байт (джерело приховано)"
    COOKIES_SERVICE_FILE_DOWNLOADED_LOG_MSG = "Файл cookie {service} завантажено для користувача {user_id} (джерело приховано)."
    
    # Admin log messages
    ADMIN_SCRIPT_NOT_FOUND_LOG_MSG = "Скрипт не знайдено: {script_path}"
    ADMIN_FAILED_SEND_STATUS_LOG_MSG = "Не вдалося надіслати початкове статусне повідомлення"
    ADMIN_ERROR_RUNNING_SCRIPT_LOG_MSG = "Помилка виконання {script_path}: {stdout}\n{stderr}"
    ADMIN_CACHE_RELOADED_AUTO_LOG_MSG = "Кеш Firebase перезавантажено автоматичним завданням."
    ADMIN_CACHE_RELOADED_ADMIN_LOG_MSG = "Кеш Firebase перезавантажено адміністратором."
    ADMIN_ERROR_RELOADING_CACHE_LOG_MSG = "Помилка перезавантаження кешу Firebase: {error}"
    ADMIN_BROADCAST_INITIATED_LOG_MSG = "Розсилку ініційовано. Текст:\n{broadcast_text}"
    ADMIN_BROADCAST_SENT_LOG_MSG = "Повідомлення розсилки надіслано всім користувачам."
    ADMIN_BROADCAST_FAILED_LOG_MSG = "Не вдалося розіслати повідомлення: {error}"
    ADMIN_CACHE_CLEARED_LOG_MSG = "Адміністратор {user_id} очистив кеш для URL: {url}"
    ADMIN_PORN_UPDATE_STARTED_LOG_MSG = "Адміністратор {user_id} запустив скрипт оновлення списку порно: {script_path}"
    ADMIN_PORN_UPDATE_COMPLETED_LOG_MSG = "Скрипт оновлення списку порно успішно завершено адміністратором {user_id}"
    ADMIN_PORN_UPDATE_FAILED_LOG_MSG = "Скрипт оновлення списку порно, запущений адміністратором {user_id}, завершився з помилкою: {error}"
    ADMIN_SCRIPT_NOT_FOUND_LOG_MSG = "Адміністратор {user_id} спробував запустити неіснуючий скрипт: {script_path}"
    ADMIN_PORN_UPDATE_ERROR_LOG_MSG = "Помилка виконання скрипта оновлення порно адміністратором {user_id}: {error}"
    ADMIN_PORN_CACHE_RELOAD_STARTED_LOG_MSG = "Адміністратор {user_id} запустив перезавантаження кешу порно"
    ADMIN_PORN_CACHE_RELOAD_ERROR_LOG_MSG = "Помилка перезавантаження кешу порно адміністратором {user_id}: {error}"
    ADMIN_PORN_CHECK_LOG_MSG = "Адміністратор {user_id} перевірив URL на NSFW: {url} - Результат: {status}"
    
    # Format log messages
    FORMAT_CHANGE_REQUESTED_LOG_MSG = "Користувач запросив зміну формату."
    FORMAT_ALWAYS_ASK_SET_LOG_MSG = "Формат встановлено в ALWAYS_ASK."
    FORMAT_UPDATED_BEST_LOG_MSG = "Формат оновлено до найкращого: {format}"
    FORMAT_UPDATED_ID_LOG_MSG = "Формат оновлено до ID {format_id}: {format}"
    FORMAT_UPDATED_ID_AUDIO_LOG_MSG = "Формат оновлено до ID {format_id} (лише аудіо): {format}"
    FORMAT_UPDATED_QUALITY_LOG_MSG = "Формат оновлено до якості {quality}: {format}"
    FORMAT_UPDATED_CUSTOM_LOG_MSG = "Формат оновлено до: {format}"
    FORMAT_MENU_SENT_LOG_MSG = "Меню формату надіслано."
    FORMAT_SELECTION_CLOSED_LOG_MSG = "Вибір формату закрито."
    FORMAT_CUSTOM_HINT_SENT_LOG_MSG = "Підказку користувацького формату надіслано."
    FORMAT_RESOLUTION_MENU_SENT_LOG_MSG = "Меню роздільної здатності формату надіслано."
    FORMAT_RETURNED_MAIN_MENU_LOG_MSG = "Повернення до головного меню формату."
    FORMAT_UPDATED_CALLBACK_LOG_MSG = "Формат оновлено до: {format}"
    FORMAT_ALWAYS_ASK_SET_CALLBACK_LOG_MSG = "Формат встановлено в ALWAYS_ASK."
    FORMAT_CODEC_SET_LOG_MSG = "Пріоритетний кодек встановлено в {codec}"
    FORMAT_CUSTOM_MENU_CLOSED_LOG_MSG = "Меню користувацького формату закрито"
    
    # Link log messages
    LINK_EXTRACTED_LOG_MSG = "Пряме посилання отримано для користувача {user_id} з {url}"
    LINK_EXTRACTION_FAILED_LOG_MSG = "Не вдалося отримати пряме посилання для користувача {user_id} з {url}: {error}"
    LINK_COMMAND_ERROR_LOG_MSG = "Помилка в команді link для користувача {user_id}: {error}"
    
    # Keyboard log messages
    KEYBOARD_SET_LOG_MSG = "Користувач {user_id} встановив клавіатуру в {setting}"
    KEYBOARD_SET_CALLBACK_LOG_MSG = "Користувач {user_id} встановив клавіатуру в {setting}"
    
    # MediaInfo log messages
    MEDIAINFO_SET_COMMAND_LOG_MSG = "MediaInfo встановлено через команду: {arg}"
    MEDIAINFO_MENU_OPENED_LOG_MSG = "Користувач відкрив меню /mediainfo."
    MEDIAINFO_MENU_CLOSED_LOG_MSG = "MediaInfo: закрито."
    MEDIAINFO_ENABLED_LOG_MSG = "MediaInfo увімкнено."
    MEDIAINFO_DISABLED_LOG_MSG = "MediaInfo вимкнено."
    
    # Split log messages
    SPLIT_SIZE_SET_ARGUMENT_LOG_MSG = "Розмір розділення встановлено в {size} байт через аргумент."
    SPLIT_MENU_OPENED_LOG_MSG = "Користувач відкрив меню /split."
    SPLIT_SELECTION_CLOSED_LOG_MSG = "Вибір розділення закрито."
    SPLIT_SIZE_SET_CALLBACK_LOG_MSG = "Розмір розділення встановлено в {size} байт."
    
    # Proxy log messages
    PROXY_SET_COMMAND_LOG_MSG = "Проксі встановлено через команду: {arg}"
    PROXY_MENU_OPENED_LOG_MSG = "Користувач відкрив меню /proxy."
    PROXY_MENU_CLOSED_LOG_MSG = "Проксі: закрито."
    PROXY_ENABLED_LOG_MSG = "Проксі увімкнено."
    PROXY_DISABLED_LOG_MSG = "Проксі вимкнено."
    
    # Other handlers log messages
    HELP_MESSAGE_CLOSED_LOG_MSG = "Повідомлення довідки закрито."
    AUDIO_HELP_SHOWN_LOG_MSG = "Показано довідку /audio"
    PLAYLIST_HELP_REQUESTED_LOG_MSG = "Користувач запросив довідку щодо плейлистів."
    PLAYLIST_HELP_CLOSED_LOG_MSG = "Довідку щодо плейлистів закрито."
    AUDIO_HINT_CLOSED_LOG_MSG = "Підказку щодо аудіо закрито."
    
    # Down and Up log messages
    DIRECT_LINK_MENU_CREATED_LOG_MSG = "Меню прямого посилання створено через кнопку LINK для користувача {user_id} з {url}"
    DIRECT_LINK_EXTRACTION_FAILED_LOG_MSG = "Не вдалося отримати пряме посилання через кнопку LINK для користувача {user_id} з {url}: {error}"
    LIST_COMMAND_EXECUTED_LOG_MSG = "Команду LIST виконано для користувача {user_id}, url: {url}"
    QUICK_EMBED_LOG_MSG = "Швидке вбудовування: {embed_url}"
    ALWAYS_ASK_MENU_SENT_LOG_MSG = "Меню 'Завжди питати' надіслано для {url}"
    CACHED_QUALITIES_MENU_CREATED_LOG_MSG = "Створено меню кешованих якостей для користувача {user_id} після помилки: {error}"
    ALWAYS_ASK_MENU_ERROR_LOG_MSG = "Помилка меню 'Завжди питати' для {url}: {error}"
    ALWAYS_ASK_FORMAT_FIXED_VIA_ARGS_MSG = "Формат зафіксовано через налаштування /args"
    ALWAYS_ASK_AUDIO_TYPE_MSG = "Аудіо"
    ALWAYS_ASK_VIDEO_TYPE_MSG = "Відео"
    ALWAYS_ASK_VIDEO_TITLE_MSG = "Відео"
    ALWAYS_ASK_NEXT_BUTTON_MSG = "Далі ▶️"
    ALWAYS_ASK_PREV_BUTTON_MSG = "◀️ Попер."
    SUBTITLES_NEXT_BUTTON_MSG = "Далі ➡️"
    PORN_ALL_TEXT_FIELDS_EMPTY_MSG = "ℹ️ Усі текстові поля порожні"
    SENDER_VIDEO_DURATION_MSG = "Тривалість відео:"
    SENDER_UPLOADING_FILE_MSG = "📤 Надсилання файлу..."
    SENDER_UPLOADING_VIDEO_MSG = "📤 Надсилання відео..."
    DOWN_UP_VIDEO_DURATION_MSG = "🎞 Тривалість відео:"
    DOWN_UP_ONE_FILE_UPLOADED_MSG = "1 файл надіслано."
    DOWN_UP_VIDEO_INFO_MSG = "📋 Інформація про відео"
    DOWN_UP_NUMBER_MSG = "Номер"
    DOWN_UP_TITLE_MSG = "Назва"
    DOWN_UP_ID_MSG = "ID"
    DOWN_UP_DOWNLOADED_VIDEO_MSG = "☑️ Відео завантажено."
    DOWN_UP_PROCESSING_UPLOAD_MSG = "📤 Обробка для надсилання..."
    DOWN_UP_SPLITTED_PART_UPLOADED_MSG = "📤 Частину {part} розділеного файлу надіслано"
    DOWN_UP_UPLOAD_COMPLETE_MSG = "✅ Надсилання завершено"
    DOWN_UP_FILES_UPLOADED_MSG = "файлів надіслано"
    
    # Always Ask Menu Button Messages
    ALWAYS_ASK_VLC_ANDROID_BUTTON_MSG = "🎬 VLC (Android)"
    ALWAYS_ASK_CLOSE_BUTTON_MSG = "🔚 Закрити"
    ALWAYS_ASK_CODEC_BUTTON_MSG = "📼КОДЕК"
    ALWAYS_ASK_DUBS_BUTTON_MSG = "🗣 ДУБЛЯЖ"
    ALWAYS_ASK_SUBS_BUTTON_MSG = "💬 СУБТИТРИ"
    ALWAYS_ASK_BROWSER_BUTTON_MSG = "🌐 Браузер"
    ALWAYS_ASK_VLC_IOS_BUTTON_MSG = "🎬 VLC (iOS)"
    
    # Always Ask Menu Callback Messages
    ALWAYS_ASK_GETTING_DIRECT_LINK_MSG = "🔗 Отримання прямого посилання..."
    ALWAYS_ASK_GETTING_FORMATS_MSG = "📃 Отримання доступних форматів..."
    ALWAYS_ASK_STARTING_GALLERY_DL_MSG = "🖼 Запуск gallery-dl…"
    
    # Always Ask Menu F-String Messages
    ALWAYS_ASK_DURATION_MSG = "⏱ <b>Тривалість:</b>"
    ALWAYS_ASK_FORMAT_MSG = "🎛 <b>Формат:</b>"
    ALWAYS_ASK_BROWSER_MSG = "🌐 <b>Браузер:</b> Відкрити у веббраузері"
    ALWAYS_ASK_AVAILABLE_FORMATS_FOR_MSG = "Доступні формати для"
    ALWAYS_ASK_HOW_TO_USE_FORMAT_IDS_MSG = "💡 Як використовувати ID форматів:"
    ALWAYS_ASK_AFTER_GETTING_LIST_MSG = "Після отримання списку використовуйте конкретний ID формату:"
    ALWAYS_ASK_FORMAT_ID_401_MSG = "• /format id 401 - завантажити формат 401"
    ALWAYS_ASK_FORMAT_ID401_MSG = "• /format id401 - те саме"
    ALWAYS_ASK_FORMAT_ID_140_AUDIO_MSG = "• /format id 140 audio - завантажити формат 140 як MP3 аудіо"
    ALWAYS_ASK_AUDIO_ONLY_FORMATS_DETECTED_MSG = "🎵 Виявлено лише аудіоформати"
    ALWAYS_ASK_THESE_FORMATS_MP3_MSG = "Ці формати буде завантажено як MP3 аудіофайли."
    ALWAYS_ASK_HOW_TO_SET_FORMAT_MSG = "💡 <b>Як встановити формат:</b>"
    ALWAYS_ASK_FORMAT_ID_134_MSG = "• <code>/format id 134</code> - Завантажити конкретний ID формату"
    ALWAYS_ASK_FORMAT_720P_MSG = "• <code>/format 720p</code> - Завантажити за якістю"
    ALWAYS_ASK_FORMAT_BEST_MSG = "• <code>/format best</code> - Завантажити найкращу якість"
    ALWAYS_ASK_FORMAT_ASK_MSG = "• <code>/format ask</code> - Завжди питати якість"
    ALWAYS_ASK_AUDIO_ONLY_FORMATS_MSG = "🎵 <b>Лише аудіоформати:</b>"
    ALWAYS_ASK_FORMAT_ID_140_AUDIO_CAPTION_MSG = "• <code>/format id 140 audio</code> - Завантажити формат 140 як MP3 аудіо"
    ALWAYS_ASK_THESE_WILL_BE_MP3_MSG = "Їх буде завантажено як MP3 аудіофайли."
    ALWAYS_ASK_USE_FORMAT_ID_MSG = "📋 Використовуйте ID формату зі списку вище"
    ALWAYS_ASK_ERROR_ORIGINAL_MESSAGE_NOT_FOUND_MSG = "❌ Помилка: Початкове повідомлення не знайдено."
    ALWAYS_ASK_FORMATS_PAGE_MSG = "Сторінка форматів"
    ALWAYS_ASK_ERROR_SHOWING_FORMATS_MENU_MSG = "❌ Помилка показу меню форматів"
    ALWAYS_ASK_ERROR_GETTING_FORMATS_MSG = "❌ Помилка отримання форматів"
    ALWAYS_ASK_ERROR_GETTING_AVAILABLE_FORMATS_MSG = "❌ Помилка отримання доступних форматів."
    ALWAYS_ASK_PLEASE_TRY_AGAIN_LATER_MSG = "Будь ласка, спробуйте пізніше."
    ALWAYS_ASK_YTDLP_CANNOT_PROCESS_MSG = "🔄 <b>yt-dlp не може обробити цей контент"
    ALWAYS_ASK_SYSTEM_RECOMMENDS_GALLERY_DL_MSG = "Система рекомендує натомість використати gallery-dl."
    ALWAYS_ASK_OPTIONS_MSG = "**Опції:**"
    ALWAYS_ASK_FOR_IMAGE_GALLERIES_MSG = "• Для галерей зображень: <code>/img 1-10</code>"
    ALWAYS_ASK_FOR_SINGLE_IMAGES_MSG = "• Для окремих зображень: <code>/img</code>"
    ALWAYS_ASK_GALLERY_DL_WORKS_BETTER_MSG = "Gallery-dl часто працює краще для Instagram, Twitter та іншого контенту соцмереж."
    ALWAYS_ASK_TRY_GALLERY_DL_BUTTON_MSG = "🖼 Спробувати Gallery-dl"
    ALWAYS_ASK_FORMAT_FIXED_VIA_ARGS_MSG = "🔒 Формат зафіксовано через /args"
    ALWAYS_ASK_SUBTITLES_MSG = "🔤 Субтитри"
    ALWAYS_ASK_DUBBED_AUDIO_MSG = "🎧 Дубльоване аудіо"
    ALWAYS_ASK_SUBTITLES_ARE_AVAILABLE_MSG = "💬 — Субтитри доступні"
    ALWAYS_ASK_CHOOSE_SUBTITLE_LANGUAGE_MSG = "💬 — Оберіть мову субтитрів"
    ALWAYS_ASK_SUBS_NOT_FOUND_MSG = "⚠️ Субтитри не знайдено, їх не буде вбудовано"
    ALWAYS_ASK_INSTANT_REPOST_MSG = "🚀 — Миттєвий репост із кешу"
    ALWAYS_ASK_CHOOSE_AUDIO_LANGUAGE_MSG = "🗣 — Оберіть мову аудіо"
    ALWAYS_ASK_NSFW_IS_PAID_MSG = "⭐️ — 🔞NSFW платний (⭐️$0.02)"
    ALWAYS_ASK_CHOOSE_DOWNLOAD_QUALITY_MSG = "📹 — Оберіть якість завантаження"
    ALWAYS_ASK_DOWNLOAD_IMAGE_MSG = "🖼 — Завантажити зображення (gallery-dl)"
    ALWAYS_ASK_WATCH_VIDEO_MSG = "👁 — Дивитися відео в poketube"
    ALWAYS_ASK_GET_DIRECT_LINK_MSG = "🔗 — Отримати пряме посилання на відео"
    ALWAYS_ASK_SHOW_AVAILABLE_FORMATS_MSG = "📃 — Показати список доступних форматів"
    ALWAYS_ASK_CHANGE_VIDEO_EXT_MSG = "📼 — Змінити розширення/кодек відео"
    ALWAYS_ASK_EMBED_BUTTON_MSG = "🚀Вбудувати"
    ALWAYS_ASK_EXTRACT_AUDIO_MSG = "🎧 — Витягти лише аудіо"
    ALWAYS_ASK_NSFW_PAID_MSG = "⭐️ — 🔞NSFW платний (⭐️$0.02)"
    ALWAYS_ASK_INSTANT_REPOST_MSG = "🚀 — Миттєвий репост із кешу"
    ALWAYS_ASK_WATCH_VIDEO_MSG = "👁 — Дивитися відео в poketube"
    ALWAYS_ASK_CHOOSE_AUDIO_LANGUAGE_MSG = "🗣 — Обрати мову аудіо"
    ALWAYS_ASK_BEST_BUTTON_MSG = "Найкраща"
    ALWAYS_ASK_OTHER_LABEL_MSG = "🎛Інше"
    ALWAYS_ASK_SUB_ONLY_BUTTON_MSG = "📝лише субтитри"
    ALWAYS_ASK_SMART_GROUPING_MSG = "Розумне групування"
    ALWAYS_ASK_ADDED_ACTION_BUTTON_ROW_3_MSG = "Додано ряд кнопок дій (3)"
    ALWAYS_ASK_ADDED_ACTION_BUTTON_ROWS_2_2_MSG = "Додано ряди кнопок дій (2+2)"
    ALWAYS_ASK_ADDED_BOTTOM_BUTTONS_TO_EXISTING_ROW_MSG = "Додано нижні кнопки до наявного ряду"
    ALWAYS_ASK_CREATED_NEW_BOTTOM_ROW_MSG = "Створено новий нижній ряд"
    ALWAYS_ASK_NO_VIDEOS_FOUND_IN_PLAYLIST_MSG = "У плейлисті не знайдено відео"
    ALWAYS_ASK_UNSUPPORTED_URL_MSG = "Непідтримуваний URL"
    ALWAYS_ASK_NO_VIDEO_COULD_BE_FOUND_MSG = "Не вдалося знайти відео"
    ALWAYS_ASK_NO_VIDEO_FOUND_MSG = "Відео не знайдено"
    ALWAYS_ASK_NO_MEDIA_FOUND_MSG = "Медіа не знайдено"
    ALWAYS_ASK_THIS_TWEET_DOES_NOT_CONTAIN_MSG = "Цей твіт не містить"
    ALWAYS_ASK_ERROR_RETRIEVING_VIDEO_INFO_MSG = "❌ <b>Помилка отримання інформації про відео:</b>"
    ALWAYS_ASK_ERROR_RETRIEVING_VIDEO_INFO_SHORT_MSG = "Помилка отримання інформації про відео"
    ALWAYS_ASK_TRY_CLEAN_COMMAND_MSG = "Виконайте команду <code>/clean</code> і спробуйте ще раз. Якщо помилка повторюється, YouTube вимагає авторизації. Оновіть cookies.txt через <code>/cookie</code> або <code>/cookies_from_browser</code> і спробуйте ще раз."
    ALWAYS_ASK_MENU_CLOSED_MSG = "Меню закрито."
    ALWAYS_ASK_MANUAL_QUALITY_SELECTION_MSG = "🎛 Ручний вибір якості"
    ALWAYS_ASK_CHOOSE_QUALITY_MANUALLY_MSG = "Оберіть якість вручну, оскільки автоматично визначити її не вдалося:"
    ALWAYS_ASK_ALL_AVAILABLE_FORMATS_MSG = "🎛 Усі доступні формати"
    ALWAYS_ASK_AVAILABLE_QUALITIES_FROM_CACHE_MSG = "📹 Доступні якості (з кешу)"
    ALWAYS_ASK_USING_CACHED_QUALITIES_MSG = "⚠️ Використовуються кешовані якості - нові формати можуть бути недоступні"
    ALWAYS_ASK_DOWNLOADING_FORMAT_MSG = "📥 Завантаження формату"
    ALWAYS_ASK_DOWNLOADING_QUALITY_MSG = "📥 Завантаження"
    ALWAYS_ASK_DOWNLOADING_HLS_MSG = "📥 Завантаження з відстеженням прогресу..."
    ALWAYS_ASK_DOWNLOADING_FORMAT_USING_MSG = "📥 Завантаження з використанням формату:"
    ALWAYS_ASK_DOWNLOADING_AUDIO_FORMAT_USING_MSG = "📥 Завантаження аудіо з використанням формату:"
    ALWAYS_ASK_DOWNLOADING_BEST_QUALITY_MSG = "📥 Завантаження найкращої якості..."
    ALWAYS_ASK_DOWNLOADING_DATABASE_MSG = "📥 Завантаження дампу бази даних..."
    ALWAYS_ASK_DOWNLOADING_IMAGES_MSG = "📥 Завантаження"
    ALWAYS_ASK_FORMATS_PAGE_FROM_CACHE_MSG = "Сторінка форматів"
    ALWAYS_ASK_FROM_CACHE_MSG = "(з кешу)"
    ALWAYS_ASK_ERROR_ORIGINAL_MESSAGE_NOT_FOUND_DETAILED_MSG = "❌ Помилка: Вихідне повідомлення не знайдено. Можливо, його було видалено. Будь ласка, надішліть посилання ще раз."
    ALWAYS_ASK_ERROR_ORIGINAL_URL_NOT_FOUND_MSG = "❌ Помилка: Вихідний URL не знайдено. Будь ласка, надішліть посилання ще раз."
    ALWAYS_ASK_DIRECT_LINK_OBTAINED_MSG = "🔗 <b>Пряме посилання отримано</b>"
    ALWAYS_ASK_TITLE_MSG = "📹 <b>Назва:</b>"
    ALWAYS_ASK_DURATION_SEC_MSG = "⏱ <b>Тривалість:</b>"
    ALWAYS_ASK_FORMAT_CODE_MSG = "🎛 <b>Формат:</b>"
    ALWAYS_ASK_VIDEO_STREAM_MSG = "🎬 <b>Відеопотік:</b>"
    ALWAYS_ASK_AUDIO_STREAM_MSG = "🎵 <b>Аудіопотік:</b>"
    ALWAYS_ASK_FAILED_TO_GET_STREAM_LINKS_MSG = "❌ Не вдалося отримати посилання на потоки"
    DIRECT_LINK_EXTRACTED_ALWAYS_ASK_LOG_MSG = "Пряме посилання витягнуто через меню 'Завжди питати' для користувача {user_id} з {url}"
    DIRECT_LINK_FAILED_ALWAYS_ASK_LOG_MSG = "Не вдалося витягти пряме посилання через меню 'Завжди питати' для користувача {user_id} з {url}: {error}"
    DIRECT_LINK_EXTRACTED_DOWN_UP_LOG_MSG = "Пряме посилання витягнуто через down_and_up_with_format для користувача {user_id} з {url}"
    DIRECT_LINK_FAILED_DOWN_UP_LOG_MSG = "Не вдалося витягти пряме посилання через down_and_up_with_format для користувача {user_id} з {url}: {error}"
    DIRECT_LINK_EXTRACTED_DOWN_AUDIO_LOG_MSG = "Пряме посилання витягнуто через down_and_audio для користувача {user_id} з {url}"
    DIRECT_LINK_FAILED_DOWN_AUDIO_LOG_MSG = "Не вдалося витягти пряме посилання через down_and_audio для користувача {user_id} з {url}: {error}"

    # Audio processing messages
    AUDIO_SENT_FROM_CACHE_MSG = "✅ Аудіо надіслано з кешу."
    AUDIO_PROCESSING_MSG = "🎙️ Аудіо обробляється..."
    AUDIO_DOWNLOADING_PROGRESS_MSG = "{process}\n📥 Завантаження аудіо:\n{bar}   {percent:.1f}%"
    AUDIO_DOWNLOAD_ERROR_MSG = "Під час завантаження аудіо сталася помилка."
    AUDIO_DOWNLOAD_COMPLETE_MSG = "{process}\n{bar}   100.0%"
    AUDIO_EXTRACTION_FAILED_MSG = "❌ Не вдалося отримати інформацію про аудіо"
    AUDIO_UNSUPPORTED_FILE_TYPE_MSG = "Пропуск непідтримуваного типу файлу в плейлисті за індексом {index}"
    AUDIO_FILE_NOT_FOUND_MSG = "Аудіофайл не знайдено після завантаження."
    AUDIO_UPLOADING_MSG = "{process}\n📤 Вивантаження аудіофайлу...\n{bar}   100.0%"
    AUDIO_SEND_FAILED_MSG = "❌ Не вдалося надіслати аудіо: {error}"
    PLAYLIST_AUDIO_SENT_LOG_MSG = "Аудіо плейлиста надіслано: {sent}/{total} файлів (якість={quality}) користувачу {user_id}"
    AUDIO_DOWNLOAD_FAILED_MSG = "❌ Не вдалося завантажити аудіо: {error}"
    DOWNLOAD_TIMEOUT_MSG = "⏰ Завантаження скасовано через тайм-аут (2 години)"
    VIDEO_DOWNLOAD_COMPLETE_MSG = "{process}\n{bar}   100.0%"

    # FFmpeg messages
    VIDEO_FILE_NOT_FOUND_MSG = "❌ Відеофайл не знайдено: {filename}"
    VIDEO_PROCESSING_ERROR_MSG = "❌ Помилка обробки відео: {error}"

    # Sender messages
    ERROR_SENDING_DESCRIPTION_FILE_MSG = "❌ Помилка надсилання файлу опису: {error}"
    CHANGE_CAPTION_HINT_MSG = "<blockquote>📝 якщо хочете змінити підпис до відео - дайте відповідь на відео новим текстом</blockquote>"

    # Always Ask Menu Messages
    NO_SUBTITLES_DETECTED_MSG = "Субтитри не виявлено"
    VIDEO_PROGRESS_MSG = "<b>Відео:</b> {current} / {total}"
    AUDIO_PROGRESS_MSG = "<b>Аудіо:</b> {current} / {total}"

    # Error messages
    ERROR_CHECK_SUPPORTED_SITES_MSG = "Перевірте <a href='https://github.com/chelaxian/tg-ytdlp-bot/wiki/YT_DLP#supported-sites'>тут</a>, чи підтримується ваш сайт"
    ERROR_COOKIE_NEEDED_MSG = "Можливо, вам потрібен <code>cookie</code> для завантаження цього відео. Спочатку очистіть робочий простір командою <b>/clean</b>"
    ERROR_COOKIE_INSTRUCTIONS_MSG = "Для YouTube - отримайте <code>cookie</code> командою <b>/cookie</b>. Для будь-якого іншого підтримуваного сайту - надішліть власний cookie (<a href='https://t.me/tg_ytdlp/203'>інструкція1</a>) (<a href='https://t.me/tg_ytdlp/214'>інструкція2</a>), а потім надішліть посилання на відео ще раз."
    CHOOSE_SUBTITLE_LANGUAGE_MSG = "Оберіть мову субтитрів"
    NO_ALTERNATIVE_AUDIO_LANGUAGES_MSG = "Немає альтернативних мов аудіо"
    CHOOSE_AUDIO_LANGUAGE_MSG = "Оберіть мову аудіо"
    PAGE_NUMBER_MSG = "Сторінка {page}"
    TOTAL_PROGRESS_MSG = "Загальний прогрес"
    SUBTITLE_MENU_CLOSED_MSG = "Меню субтитрів закрито."
    SUBTITLE_LANGUAGE_SET_MSG = "Мову субтитрів встановлено: {value}"
    AUDIO_SET_MSG = "Аудіо встановлено: {value}"
    FILTERS_UPDATED_MSG = "Фільтри оновлено"

    # Always Ask Menu Buttons
    BACK_BUTTON_TEXT = "🔙Назад"
    CLOSE_BUTTON_TEXT = "🔚Закрити"
    LIST_BUTTON_TEXT = "📃Список"
    IMAGE_BUTTON_TEXT = "🖼Зображення"

    # Always Ask Menu Notes
    QUALITIES_NOT_AUTO_DETECTED_NOTE = "<blockquote>⚠️ Якості не визначено автоматично\nНатисніть кнопку 'Інше', щоб побачити всі доступні формати.</blockquote>"

    # Live Stream Messages
    LIVE_STREAM_DETECTED_MSG = "🚫 **Виявлено пряму трансляцію**\n\nЗавантаження поточних або нескінченних прямих трансляцій не дозволено.\n\nБудь ласка, дочекайтеся завершення трансляції та спробуйте завантажити знову, коли:\n• Тривалість трансляції відома\n• Трансляцію завершено\n"
    AV1_NOT_AVAILABLE_FORMAT_SELECT_MSG = "Будь ласка, оберіть інший формат за допомогою команди `/format`."

    # Direct Link Messages
    DIRECT_LINK_OBTAINED_MSG = "🔗 <b>Пряме посилання отримано</b>\n\n"
    TITLE_FIELD_MSG = "📹 <b>Назва:</b> {title}\n"
    DURATION_FIELD_MSG = "⏱ <b>Тривалість:</b> {duration} с\n"
    FORMAT_FIELD_MSG = "🎛 <b>Формат:</b> <code>{format_spec}</code>\n\n"
    VIDEO_STREAM_FIELD_MSG = "🎬 <b>Відеопотік:</b>\n<blockquote expandable><a href=\"{video_url}\">{video_url}</a></blockquote>\n\n"
    AUDIO_STREAM_FIELD_MSG = "🎵 <b>Аудіопотік:</b>\n<blockquote expandable><a href=\"{audio_url}\">{audio_url}</a></blockquote>\n\n"

    # Processing Error Messages
    FILE_PROCESSING_ERROR_INVALID_CHARS_MSG = "❌ **Помилка обробки файлу**\n\nВідео завантажено, але його не вдається обробити через неприпустимі символи в імені файлу.\n\n"
    FILE_PROCESSING_ERROR_INVALID_ARG_MSG = "❌ **Помилка обробки файлу**\n\nВідео завантажено, але його не вдається обробити через помилку неприпустимого аргументу.\n\n"
    FORMAT_NOT_AVAILABLE_MSG = "❌ **Формат недоступний**\n\nЗапитаний формат відео недоступний для цього відео.\n\n"
    FORMAT_ID_NOT_FOUND_MSG = "❌ ID формату {format_id} не знайдено для цього відео.\n\nДоступні ID форматів: {available_ids}\n"
    AV1_FORMAT_NOT_AVAILABLE_MSG = "❌ **Формат AV1 недоступний для цього відео.**\n\n**Доступні формати:**\n{formats_text}\n\n"

    # Additional Error Messages
    AUDIO_FILE_PROCESSING_ERROR_INVALID_CHARS_MSG = "❌ **Помилка обробки файлу**\n\nАудіо завантажено, але його не вдається обробити через неприпустимі символи в імені файлу.\n\n"
    AUDIO_FILE_PROCESSING_ERROR_INVALID_ARG_MSG = "❌ **Помилка обробки файлу**\n\nАудіо завантажено, але його не вдається обробити через помилку неприпустимого аргументу.\n\n"

    # Keyboard Buttons
    CLEAN_EMOJI = "🧹"
    COOKIE_EMOJI = "🍪"
    SETTINGS_EMOJI = "⚙️"
    PROXY_EMOJI = "🌐"
    IMAGE_EMOJI = "🖼"
    SEARCH_EMOJI = "🔍"
    VIDEO_EMOJI = "📼"
    USAGE_EMOJI = "📊"
    SPLIT_EMOJI = "✂️"
    AUDIO_EMOJI = "🎧"
    SUBTITLE_EMOJI = "💬"
    LANGUAGE_EMOJI = "🌎"
    TAG_EMOJI = "#️⃣"
    HELP_EMOJI = "🆘"
    LIST_EMOJI = "📃"
    PLAY_EMOJI = "⏯️"
    KEYBOARD_EMOJI = "🎹"
    LINK_EMOJI = "🔗"
    ARGS_EMOJI = "🧰"
    NSFW_EMOJI = "🔞"
    LIST_EMOJI = "📃"

    # NSFW Content Messages
    PORN_CONTENT_CANNOT_DOWNLOAD_MSG = "Користувач надіслав порнографічний контент. Його не можна завантажити."

    # Additional Log Messages
    NSFW_BLUR_SET_COMMAND_LOG_MSG = "Розмиття NSFW встановлено через команду: {arg}"
    NSFW_MENU_OPENED_LOG_MSG = "Користувач відкрив меню /nsfw."
    NSFW_MENU_CLOSED_LOG_MSG = "NSFW: закрито."
    COOKIES_DOWNLOAD_FAILED_LOG_MSG = "Не вдалося завантажити cookie {service}: статус={status} (url приховано)"
    COOKIES_DOWNLOAD_ERROR_LOG_MSG = "Помилка завантаження cookie {service}: {error} (url приховано)"
    COOKIES_DOWNLOAD_UNEXPECTED_ERROR_LOG_MSG = "Неочікувана помилка під час завантаження cookie {service} (url приховано): {error_type}: {error}"
    COOKIES_FILE_UPDATED_LOG_MSG = "Файл cookie оновлено для користувача {user_id}."
    COOKIES_INVALID_CONTENT_LOG_MSG = "Користувач {user_id} надав недійсний вміст cookie."
    COOKIES_YOUTUBE_URLS_EMPTY_LOG_MSG = "URL YouTube cookie порожні для користувача {user_id}."
    COOKIES_YOUTUBE_DOWNLOADED_VALIDATED_LOG_MSG = "YouTube cookies завантажено та перевірено для користувача {user_id} з джерела {source}."
    COOKIES_YOUTUBE_ALL_FAILED_LOG_MSG = "Усі джерела YouTube cookie не спрацювали для користувача {user_id}."
    ADMIN_CHECK_PORN_ERROR_LOG_MSG = "Помилка в команді check_porn від адміністратора {admin_id}: {error}"
    SPLIT_SIZE_SET_CALLBACK_LOG_MSG = "Розмір частини для розділення встановлено на {size} байт."
    VIDEO_UPLOAD_COMPLETED_SPLITTING_LOG_MSG = "Вивантаження відео завершено з розділенням файлу."
    PLAYLIST_VIDEOS_SENT_LOG_MSG = "Відео плейлиста надіслано: {sent}/{total} файлів (якість={quality}) користувачу {user_id}"
    UNKNOWN_ERROR_MSG = "❌ Невідома помилка: {error}"
    SKIPPING_UNSUPPORTED_FILE_TYPE_MSG = "Пропуск непідтримуваного типу файлу в плейлисті за індексом {index}"
    FFMPEG_NOT_FOUND_MSG = "❌ FFmpeg не знайдено. Будь ласка, встановіть FFmpeg."
    CONVERSION_TO_MP4_FAILED_MSG = "❌ Не вдалося конвертувати в MP4: {error}"
    EMBEDDING_SUBTITLES_WARNING_MSG = "⚠️ Вбудовування субтитрів може тривати довго (до 1 хв на 1 хв відео)!\n🔥 Починаємо вшивання субтитрів..."
    SUBTITLES_CANNOT_EMBED_LIMITS_MSG = "ℹ️ Субтитри не можна вбудувати через ліміти (якість/тривалість/розмір)"
    SUBTITLES_NOT_AVAILABLE_LANGUAGE_MSG = "ℹ️ Субтитри недоступні для обраної мови"
    ERROR_SENDING_VIDEO_MSG = "❌ Помилка надсилання відео: {error}"
    PLAYLIST_VIDEOS_SENT_MSG = "✅ Відео плейлиста надіслано: {sent}/{total} файлів."
    DOWNLOAD_CANCELLED_TIMEOUT_MSG = "⏰ Завантаження скасовано через тайм-аут (2 години)"
    FAILED_DOWNLOAD_VIDEO_MSG = "❌ Не вдалося завантажити відео: {error}"
    ERROR_SUBTITLES_NOT_FOUND_MSG = "❌ Помилка: {error}"

    # Args command error messages
    ARGS_JSON_MUST_BE_OBJECT_MSG = "❌ JSON має бути об'єктом (словником)."
    ARGS_INVALID_JSON_FORMAT_MSG = "❌ Неправильний формат JSON. Будь ласка, надайте коректний JSON."
    ARGS_VALUE_MUST_BE_BETWEEN_MSG = "❌ Значення має бути між {min_val} і {max_val}."
    ARGS_PARAM_SET_TO_MSG = "✅ {description} встановлено на: <code>{value}</code>"

    # Args command button texts
    ARGS_TRUE_BUTTON_MSG = "✅ Істина"
    ARGS_FALSE_BUTTON_MSG = "❌ Хибність"
    ARGS_BACK_BUTTON_MSG = "🔙 Назад"
    ARGS_CLOSE_BUTTON_MSG = "🔚 Закрити"

    # Args command status texts
    ARGS_STATUS_TRUE_MSG = "✅"
    ARGS_STATUS_FALSE_MSG = "❌"
    ARGS_STATUS_TRUE_DISPLAY_MSG = "✅ Істина"
    ARGS_STATUS_FALSE_DISPLAY_MSG = "❌ Хибність"
    ARGS_NOT_SET_MSG = "Не встановлено"

    # Boolean values for import/export (all possible variations)
    ARGS_BOOLEAN_TRUE_VALUES = ["Так", "так", "Да", "да", "True", "true", "1", "yes", "on", "✅"]
    ARGS_BOOLEAN_FALSE_VALUES = ["Ні", "ні", "Нет", "нет", "False", "false", "0", "no", "off", "❌"]

    # Args command status indicators
    ARGS_STATUS_SELECTED_MSG = "✅"
    ARGS_STATUS_UNSELECTED_MSG = "⚪"

    # Down and Up error messages
    DOWN_UP_AV1_NOT_AVAILABLE_MSG = "❌ Формат AV1 недоступний для цього відео.\n\nДоступні формати:\n{formats_text}"
    DOWN_UP_ERROR_DOWNLOADING_MSG = "❌ Помилка завантаження: {error_message}"
    DOWN_UP_NO_VIDEOS_PLAYLIST_MSG = "❌ У плейлисті не знайдено відео за індексом {index}."
    DOWN_UP_VIDEO_CONVERSION_FAILED_INVALID_MSG = "❌ **Не вдалося конвертувати відео**\n\nВідео не можна конвертувати в MP4 через помилку неприпустимого аргументу.\n\n"
    DOWN_UP_VIDEO_CONVERSION_FAILED_MSG = "❌ **Не вдалося конвертувати відео**\n\nВідео не можна конвертувати в MP4.\n\n"
    DOWN_UP_FAILED_STREAM_LINKS_MSG = "❌ Не вдалося отримати посилання на потоки"
    DOWN_UP_ERROR_GETTING_LINK_MSG = "❌ <b>Помилка отримання посилання:</b>\n{error_msg}"
    DOWN_UP_NO_CONTENT_FOUND_MSG = "❌ Контент не знайдено за індексом {index}"

    # Always Ask Menu error messages
    AA_ERROR_ORIGINAL_NOT_FOUND_MSG = "❌ Помилка: Вихідне повідомлення не знайдено."
    AA_ERROR_URL_NOT_FOUND_MSG = "❌ Помилка: URL не знайдено."
    AA_ERROR_URL_NOT_EMBEDDABLE_MSG = "❌ Цей URL не можна вбудувати."
    AA_ERROR_CODEC_NOT_AVAILABLE_MSG = "❌ Кодек {codec} недоступний для цього відео"
    AA_ERROR_FORMAT_NOT_AVAILABLE_MSG = "❌ Формат {format} недоступний для цього відео"

    # Always Ask Menu button texts
    AA_AVC_BUTTON_MSG = "✅ AVC"
    AA_AVC_BUTTON_INACTIVE_MSG = "☑️ AVC"
    AA_AVC_BUTTON_UNAVAILABLE_MSG = "❌ AVC"
    AA_AV1_BUTTON_MSG = "✅ AV1"
    AA_AV1_BUTTON_INACTIVE_MSG = "☑️ AV1"
    AA_AV1_BUTTON_UNAVAILABLE_MSG = "❌ AV1"
    AA_VP9_BUTTON_MSG = "✅ VP9"
    AA_VP9_BUTTON_INACTIVE_MSG = "☑️ VP9"
    AA_VP9_BUTTON_UNAVAILABLE_MSG = "❌ VP9"
    AA_MP4_BUTTON_MSG = "✅ MP4"
    AA_MP4_BUTTON_INACTIVE_MSG = "☑️ MP4"
    AA_MP4_BUTTON_UNAVAILABLE_MSG = "❌ MP4"
    AA_MKV_BUTTON_MSG = "✅ MKV"
    AA_MKV_BUTTON_INACTIVE_MSG = "☑️ MKV"
    AA_MKV_BUTTON_UNAVAILABLE_MSG = "❌ MKV"

    # Flood limit messages
    FLOOD_LIMIT_TRY_LATER_MSG = "⏳ Ліміт флуду. Спробуйте пізніше."

    # Cookies command button texts
    COOKIES_BROWSER_BUTTON_MSG = "✅ {browser_name}"
    COOKIES_CHECK_COOKIE_BUTTON_MSG = "✅ Перевірити Cookie"

    # Proxy command button texts
    PROXY_ON_BUTTON_MSG = "✅ УВІМК"
    PROXY_OFF_BUTTON_MSG = "❌ ВИМК"
    PROXY_CLOSE_BUTTON_MSG = "🔚Закрити"

    # MediaInfo command button texts
    MEDIAINFO_ON_BUTTON_MSG = "✅ УВІМК"
    MEDIAINFO_OFF_BUTTON_MSG = "❌ ВИМК"
    MEDIAINFO_CLOSE_BUTTON_MSG = "🔚Закрити"

    # Format command button texts
    FORMAT_AVC1_BUTTON_MSG = "✅ avc1 (H.264)"
    FORMAT_AVC1_BUTTON_INACTIVE_MSG = "☑️ avc1 (H.264)"
    FORMAT_AV01_BUTTON_MSG = "✅ av01 (AV1)"
    FORMAT_AV01_BUTTON_INACTIVE_MSG = "☑️ av01 (AV1)"
    FORMAT_VP9_BUTTON_MSG = "✅ vp09 (VP9)"
    FORMAT_VP9_BUTTON_INACTIVE_MSG = "☑️ vp09 (VP9)"
    FORMAT_MKV_ON_BUTTON_MSG = "✅ MKV: УВІМК"
    FORMAT_MKV_OFF_BUTTON_MSG = "☑️ MKV: ВИМК"

    # Subtitles command button texts
    SUBS_LANGUAGE_CHECKMARK_MSG = "✅ "
    SUBS_AUTO_EMOJI_MSG = "✅"
    SUBS_AUTO_EMOJI_INACTIVE_MSG = "☑️"
    SUBS_ALWAYS_ASK_EMOJI_MSG = "✅"
    SUBS_ALWAYS_ASK_EMOJI_INACTIVE_MSG = "☑️"

    # NSFW command button texts
    NSFW_ON_NO_BLUR_MSG = "✅ УВІМК (Без розмиття)"
    NSFW_ON_NO_BLUR_INACTIVE_MSG = "☑️ УВІМК (Без розмиття)"
    NSFW_OFF_BLUR_MSG = "✅ ВИМК (Розмиття)"
    NSFW_OFF_BLUR_INACTIVE_MSG = "☑️ ВИМК (Розмиття)"

    # Admin command status texts
    ADMIN_STATUS_NSFW_MSG = "🔞"
    ADMIN_STATUS_CLEAN_MSG = "✅"
    ADMIN_STATUS_NSFW_TEXT_MSG = "NSFW"
    ADMIN_STATUS_CLEAN_TEXT_MSG = "Чистий"

    # Admin command additional messages
    ADMIN_ERROR_PROCESSING_REPLY_MSG = "Помилка обробки відповіді для користувача {user}: {error}"
    ADMIN_ERROR_SENDING_BROADCAST_MSG = "Помилка надсилання розсилки користувачу {user}: {error}"
    ADMIN_LOGS_FORMAT_MSG = "Логи {bot_name}\nКористувач: {user_id}\nУсього логів: {total}\nПоточний час: {now}\n\n{logs}"
    ADMIN_BOT_DATA_FORMAT_MSG = "{bot_name} {path}\nУсього {path}: {count}\nПоточний час: {now}\n\n{data}"
    ADMIN_TOTAL_USERS_MSG = "<i>Усього користувачів: {count}</i>\nОстанні 20 {path}:\n\n{display_list}"
    ADMIN_PORN_CACHE_RELOADED_MSG = "Кеші порно перезавантажено адміністратором {admin_id}. Домени: {domains}, Ключові слова: {keywords}, Сайти: {sites}, БІЛИЙ СПИСОК: {whitelist}, СІРИЙ СПИСОК: {greylist}, ЧОРНИЙ СПИСОК: {black_list}, БІЛІ КЛЮЧОВІ СЛОВА: {white_keywords}, ПРОКСІ ДОМЕНИ: {proxy_domains}, ПРОКСІ_2_ДОМЕНИ: {proxy_2_domains}, ЧИСТИЙ ЗАПИТ: {clean_query}, БЕЗ_КУКІ_ДОМЕНИ: {no_cookie_domains}"

    # Args command additional messages
    ARGS_ERROR_SENDING_TIMEOUT_MSG = "Помилка надсилання повідомлення про тайм-аут: {error}"

    # Language selection messages
    LANG_SELECTION_MSG = "🌍 <b>Оберіть мову</b>\n\n🇺🇸 English\n🇷🇺 Русский\n🇸🇦 العربية\n🇮🇳 हिन्दी\n🇨🇳 中文\n🇯🇵 日本語\n🇺🇦 Українська"
    LANG_CHANGED_MSG = "✅ Мову змінено на {lang_name}"
    LANG_ERROR_MSG = "❌ Помилка зміни мови"
    LANG_CLOSED_MSG = "Вибір мови закрито"
    # Clean command additional messages

    # Cookies command additional messages
    COOKIES_BROWSER_CALLBACK_MSG = "[БРАУЗЕР] callback: {callback_data}"
    COOKIES_ADDING_BROWSER_MONITORING_MSG = "Додавання кнопки моніторингу браузера з URL: {miniapp_url}"
    COOKIES_BROWSER_MONITORING_URL_NOT_CONFIGURED_MSG = "URL моніторингу браузера не налаштовано: {miniapp_url}"

    # Format command additional messages

    # Keyboard command additional messages
    KEYBOARD_SETTING_UPDATED_MSG = "🎹 **Налаштування клавіатури оновлено!**\n\nНове налаштування: **{setting}**"
    KEYBOARD_FAILED_HIDE_MSG = "Не вдалося приховати клавіатуру: {error}"

    # Link command additional messages
    LINK_USING_WORKING_YOUTUBE_COOKIES_MSG = "Використовуються робочі YouTube cookies для отримання посилання для користувача {user_id}"
    LINK_NO_WORKING_YOUTUBE_COOKIES_MSG = "Немає робочих YouTube cookies для отримання посилання для користувача {user_id}"
    LINK_USING_EXISTING_YOUTUBE_COOKIES_MSG = "Використовуються наявні YouTube cookies для отримання посилання для користувача {user_id}"
    LINK_NO_YOUTUBE_COOKIES_FOUND_MSG = "YouTube cookies не знайдено для отримання посилання для користувача {user_id}"
    LINK_COPIED_GLOBAL_COOKIE_FILE_MSG = "Глобальний файл cookie скопійовано до папки користувача {user_id} для отримання посилання"

    # MediaInfo command additional messages
    MEDIAINFO_USER_REQUESTED_MSG = "[MEDIAINFO] Користувач {user_id} запитав команду mediainfo"
    MEDIAINFO_USER_IS_ADMIN_MSG = "[MEDIAINFO] Користувач {user_id} адміністратор: {is_admin}"
    MEDIAINFO_USER_IS_IN_CHANNEL_MSG = "[MEDIAINFO] Користувач {user_id} у каналі: {is_in_channel}"
    MEDIAINFO_ACCESS_DENIED_MSG = "[MEDIAINFO] Користувачу {user_id} доступ заборонено - не адміністратор і не в каналі"
    MEDIAINFO_ACCESS_GRANTED_MSG = "[MEDIAINFO] Користувачу {user_id} доступ дозволено"
    MEDIAINFO_CALLBACK_MSG = "[MEDIAINFO] callback: {callback_data}"

    # URL Parser error messages
    URL_PARSER_ADMIN_ONLY_MSG = "❌ Ця команда доступна лише адміністраторам."

    # Helper messages
    HELPER_DOWNLOAD_FINISHED_PO_MSG = "✅ Завантаження завершено з підтримкою PO токена"
    HELPER_FLOOD_LIMIT_TRY_LATER_MSG = "⏳ Ліміт флуду. Спробуйте пізніше."

    # Database error messages
    DB_REST_TOKEN_REFRESH_ERROR_MSG = "❌ Помилка оновлення REST токена: {error}"
    DB_ERROR_CLOSING_SESSION_MSG = "❌ Помилка закриття сесії Firebase: {error}"
    DB_ERROR_INITIALIZING_BASE_MSG = "❌ Помилка ініціалізації базової структури БД: {error}"

    DB_NOT_ALL_PARAMETERS_SET_MSG = "❌ Не всі параметри встановлено в config.py (FIREBASE_CONF, FIREBASE_USER, FIREBASE_PASSWORD)"
    DB_DATABASE_URL_NOT_SET_MSG = "❌ FIREBASE_CONF.databaseURL не встановлено"
    DB_API_KEY_NOT_SET_MSG = "❌ FIREBASE_CONF.apiKey не встановлено для отримання idToken"
    DB_ERROR_DOWNLOADING_DUMP_MSG = "❌ Помилка завантаження дампу Firebase: {error}"
    DB_FAILED_DOWNLOAD_DUMP_REST_MSG = "❌ Не вдалося завантажити дамп Firebase через REST"
    DB_ERROR_DOWNLOAD_RELOAD_CACHE_MSG = "❌ Помилка в _download_and_reload_cache: {error}"
    DB_ERROR_RUNNING_AUTO_RELOAD_MSG = "❌ Помилка запуску автоматичного reload_cache (спроба {attempt}/{max_retries}): {error}"
    DB_ALL_RETRY_ATTEMPTS_FAILED_MSG = "❌ Усі повторні спроби не вдалися"
    DB_STARTING_FIREBASE_DUMP_MSG = "🔄 Початок завантаження дампу Firebase о {datetime}"
    DB_DEPENDENCY_NOT_AVAILABLE_MSG = "⚠️ Залежність недоступна: requests або Session"
    DB_DATABASE_EMPTY_MSG = "⚠️ База даних порожня"

    # Magic.py error messages
    MAGIC_ERROR_CLOSING_LOGGER_MSG = "❌ Помилка закриття логера: {error}"
    MAGIC_ERROR_DURING_CLEANUP_MSG = "❌ Помилка під час очищення: {error}"

    # Update from repo error messages
    UPDATE_CLONE_ERROR_MSG = "❌ Помилка клонування: {error}"
    UPDATE_CLONE_TIMEOUT_MSG = "❌ Тайм-аут клонування"
    UPDATE_CLONE_EXCEPTION_MSG = "❌ Виняток під час клонування: {error}"
    UPDATE_CANCELED_BY_USER_MSG = "❌ Оновлення скасовано користувачем"

    # Update from repo success messages
    UPDATE_REPOSITORY_CLONED_SUCCESS_MSG = "✅ Репозиторій успішно клоновано"
    UPDATE_BACKUPS_MOVED_MSG = "✅ Резервні копії переміщено до _backup/"

    # Magic.py success messages
    MAGIC_ALL_MODULES_LOADED_MSG = "✅ Усі модулі завантажено"
    MAGIC_CLEANUP_COMPLETED_MSG = "✅ Очищення завершено під час виходу"
    MAGIC_SIGNAL_RECEIVED_MSG = "\n🛑 Отримано сигнал {signal}, коректне завершення роботи..."

    # Removed duplicate logger messages - these are user messages, not logger messages

    # Download status messages
    DOWNLOAD_STATUS_PLEASE_WAIT_MSG = "Будь ласка, зачекайте..."
    DOWNLOAD_STATUS_HOURGLASS_EMOJIS = ["⏳", "⌛"]
    DOWNLOAD_STATUS_DOWNLOADING_HLS_MSG = "📥 Завантаження HLS потоку:"
    DOWNLOAD_STATUS_WAITING_FRAGMENTS_MSG = "очікування фрагментів"

    # Restore from backup messages
    RESTORE_BACKUP_NOT_FOUND_MSG = "❌ Резервну копію {ts} не знайдено в _backup/"
    RESTORE_FAILED_RESTORE_MSG = "❌ Не вдалося відновити {src} -> {dest_path}: {e}"
    RESTORE_SUCCESS_RESTORED_MSG = "✅ Відновлено: {dest_path}"

    # Image command messages
    IMG_INSTAGRAM_AUTH_ERROR_MSG = "❌ <b>{error_type}</b>\n\n<b>URL:</b> <code>{url}</code>\n\n<b>Деталі:</b> {error_details}\n\nЗавантаження зупинено через критичну помилку.\n\n💡 <b>Порада:</b> Якщо ви отримуєте помилку 401 Unauthorized, спробуйте скористатися командою <code>/cookie instagram</code> або надішліть власні cookies для автентифікації в Instagram."

    # Porn filter messages
    PORN_DOMAIN_BLACKLIST_MSG = "❌ Домен у чорному списку порно: {domain_parts}"
    PORN_KEYWORDS_FOUND_MSG = "❌ Знайдено порно ключові слова: {keywords}"
    PORN_DOMAIN_WHITELIST_MSG = "✅ Домен у білому списку: {domain}"
    PORN_WHITELIST_KEYWORDS_MSG = "✅ Знайдено ключові слова білого списку: {keywords}"
    PORN_NO_KEYWORDS_FOUND_MSG = "✅ Порно ключові слова не знайдено"

    # Audio download messages
    AUDIO_TIKTOK_API_ERROR_SKIP_MSG = "⚠️ Помилка TikTok API за індексом {index}, перехід до наступного аудіо..."

    # Video download messages
    VIDEO_TIKTOK_API_ERROR_SKIP_MSG = "⚠️ Помилка TikTok API за індексом {index}, перехід до наступного відео..."

    # URL Parser messages
    URL_PARSER_USER_ENTERED_URL_LOG_MSG = "Користувач ввів <b>url</b>\n <b>ім'я користувача:</b> {user_name}\nURL: {url}"
    URL_PARSER_USER_ENTERED_INVALID_MSG = "<b>Користувач ввів таке:</b> {input}\n{error_msg}"

    # Channel subscription messages
    CHANNEL_JOIN_BUTTON_MSG = "Приєднатися до каналу"

    # Handler registry messages
    HANDLER_REGISTERING_MSG = "🔍 Реєстрація обробника: {handler_type} - {func_name}"

    # Clean command button messages
    CLEAN_COOKIE_DOWNLOAD_BUTTON_MSG = "📥 /cookie - Завантажити мої 5 cookies"
    CLEAN_COOKIES_FROM_BROWSER_BUTTON_MSG = "🌐 /cookies_from_browser - Отримати YT-cookie з браузера"
    CLEAN_CHECK_COOKIE_BUTTON_MSG = "🔎 /check_cookie - Перевірити ваш файл cookie"
    CLEAN_SAVE_AS_COOKIE_BUTTON_MSG = "🔖 /save_as_cookie - Завантажити свої cookie"

    # List command messages
    LIST_CLOSE_BUTTON_MSG = "🔚 Закрити"
    LIST_AVAILABLE_FORMATS_HEADER_MSG = "Доступні формати для: {url}"
    LIST_FORMATS_FILE_NAME_MSG = "formats_{user_id}.txt"

    # Other handlers button messages
    OTHER_AUDIO_HINT_CLOSE_BUTTON_MSG = "🔚Закрити"
    OTHER_PLAYLIST_HELP_CLOSE_BUTTON_MSG = "🔚Закрити"

    # Search command button messages
    SEARCH_CLOSE_BUTTON_MSG = "🔚Закрити"

    # Tag command button messages
    TAG_CLOSE_BUTTON_MSG = "🔚Закрити"

    # Magic.py callback messages
    MAGIC_HELP_CLOSED_MSG = "Довідку закрито."

    # URL extractor callback messages
    URL_EXTRACTOR_CLOSED_MSG = "Закрито"
    URL_EXTRACTOR_ERROR_OCCURRED_MSG = "Сталася помилка"

    # FFmpeg messages
    FFMPEG_NOT_FOUND_MSG = "ffmpeg не знайдено в PATH або директорії проєкту. Будь ласка, встановіть FFmpeg."
    YTDLP_NOT_FOUND_MSG = "Бінарний файл yt-dlp не знайдено в PATH або директорії проєкту. Будь ласка, встановіть yt-dlp."
    FFMPEG_VIDEO_SPLIT_EXCESSIVE_MSG = "Відео буде розділено на {rounds} частин, що може бути надмірно"
    FFMPEG_SPLITTING_VIDEO_PART_MSG = "Розділення частини відео {current}/{total}: з {start_time:.2f}с до {end_time:.2f}с"
    FFMPEG_FAILED_CREATE_SPLIT_PART_MSG = "Не вдалося створити частину розділення {part}: {target_name}"
    FFMPEG_SUCCESSFULLY_CREATED_SPLIT_PART_MSG = "Успішно створено частину розділення {part}: {target_name} ({size} байт)"
    FFMPEG_ERROR_SPLITTING_VIDEO_PART_MSG = "Помилка розділення частини відео {part}: {error}"
    FFMPEG_VIDEO_SPLIT_SUCCESS_MSG = "Відео успішно розділено на {count} частин"
    FFMPEG_ERROR_VIDEO_SPLITTING_PROCESS_MSG = "Помилка в процесі розділення відео: {error}"
    FFMPEG_FFPROBE_BYPASS_ERROR_MSG = "[FFPROBE BYPASS] Помилка під час обробки відео {video_path}: {error}"
    FFMPEG_VIDEO_FILE_NOT_EXISTS_MSG = "Відеофайл не існує: {video_path}"
    FFMPEG_ERROR_PARSING_DIMENSIONS_MSG = "Помилка парсингу розмірів '{size_result}': {error}"
    FFMPEG_COULD_NOT_DETERMINE_DIMENSIONS_MSG = "Не вдалося визначити розміри відео з '{size_result}', використовуємо типові: {width}x{height}"
    FFMPEG_ERROR_CREATING_THUMBNAIL_MSG = "Помилка створення мініатюри: {stderr}"
    FFMPEG_ERROR_PARSING_DURATION_MSG = "Помилка парсингу тривалості відео: {error}, результат був: {result}"
    FFMPEG_THUMBNAIL_NOT_CREATED_MSG = "Мініатюру не створено в {thumb_dir}, використовується типова"
    FFMPEG_COMMAND_EXECUTION_ERROR_MSG = "Помилка виконання команди: {error}"
    FFMPEG_ERROR_CREATING_THUMBNAIL_WITH_FFMPEG_MSG = "Помилка створення мініатюри за допомогою FFmpeg: {error}"

    # Gallery-dl messages
    GALLERY_DL_SKIPPING_NON_DICT_CONFIG_MSG = "Пропуск секції конфігурації, що не є словником: {section}={opts}"
    GALLERY_DL_SETTING_CONFIG_MSG = "Встановлення {section}.{key} = {value}"
    GALLERY_DL_USING_USER_COOKIES_MSG = "[gallery-dl] Використання користувацьких cookies: {cookie_path}"
    GALLERY_DL_USING_YOUTUBE_COOKIES_MSG = "Використання YouTube cookies для користувача {user_id}"
    GALLERY_DL_COPIED_GLOBAL_COOKIE_MSG = "Глобальний файл cookie скопійовано до папки користувача {user_id}"
    GALLERY_DL_USING_COPIED_GLOBAL_COOKIES_MSG = "[gallery-dl] Використання скопійованих глобальних cookies як користувацьких: {cookie_path}"
    GALLERY_DL_FAILED_COPY_GLOBAL_COOKIE_MSG = "Не вдалося скопіювати глобальний файл cookie для користувача {user_id}: {error}"
    GALLERY_DL_USING_NO_COOKIES_MSG = "Використання --no-cookies для домену: {url}"
    GALLERY_DL_PROXY_REQUESTED_FAILED_MSG = "Проксі запитано, але не вдалося імпортувати/отримати конфігурацію: {error}"
    GALLERY_DL_FORCE_USING_PROXY_MSG = "Примусове використання проксі для gallery-dl: {proxy_url}"
    GALLERY_DL_PROXY_CONFIG_INCOMPLETE_MSG = "Проксі запитано, але конфігурація проксі неповна"
    GALLERY_DL_PROXY_HELPER_FAILED_MSG = "Помилка помічника проксі: {error}"
    GALLERY_DL_PARSING_EXTRACTOR_ITEMS_MSG = "Парсинг елементів екстрактора..."
    GALLERY_DL_ITEM_COUNT_MSG = "Елемент {count}: {item}"
    GALLERY_DL_FOUND_METADATA_TAG2_MSG = "Знайдено метадані (тег 2): {info}"
    GALLERY_DL_FOUND_URL_TAG3_MSG = "Знайдено URL (тег 3): {url}, метадані: {metadata}"
    GALLERY_DL_FOUND_METADATA_LEGACY_MSG = "Знайдено метадані (застарілі): {info}"
    GALLERY_DL_FOUND_URL_LEGACY_MSG = "Знайдено URL (застарілий): {url}"
    GALLERY_DL_FOUND_FILENAME_MSG = "Знайдено ім'я файлу: {filename}"
    GALLERY_DL_FOUND_DIRECTORY_MSG = "Знайдено директорію: {directory}"
    GALLERY_DL_FOUND_EXTENSION_MSG = "Знайдено розширення: {extension}"
    GALLERY_DL_PARSED_ITEMS_MSG = "Розпарсено {count} елементів, інформація: {info}, резерв: {fallback}"
    GALLERY_DL_SETTING_CONFIG_MSG2 = "Встановлення конфігурації gallery-dl: {config}"
    GALLERY_DL_TRYING_STRATEGY_A_MSG = "Пробуємо Стратегію A: extractor.find + items()"
    GALLERY_DL_EXTRACTOR_MODULE_NOT_FOUND_MSG = "Модуль gallery_dl.extractor не знайдено"
    GALLERY_DL_EXTRACTOR_FIND_NOT_AVAILABLE_MSG = "gallery_dl.extractor.find() недоступний у цій збірці"
    GALLERY_DL_CALLING_EXTRACTOR_FIND_MSG = "Виклик extractor.find({url})"
    GALLERY_DL_NO_EXTRACTOR_MATCHED_MSG = "Жоден екстрактор не підійшов до URL"
    GALLERY_DL_SETTING_COOKIES_ON_EXTRACTOR_MSG = "Встановлення cookies для екстрактора: {cookie_path}"
    GALLERY_DL_FAILED_SET_COOKIES_ON_EXTRACTOR_MSG = "Не вдалося встановити cookies для екстрактора: {error}"
    GALLERY_DL_EXTRACTOR_FOUND_CALLING_ITEMS_MSG = "Екстрактор знайдено, виклик items()"
    GALLERY_DL_STRATEGY_A_SUCCEEDED_MSG = "Стратегія A успішна, отримано інформацію: {info}"
    GALLERY_DL_STRATEGY_A_NO_VALID_INFO_MSG = "Стратегія A: extractor.items() повернув недійсну інформацію"
    GALLERY_DL_STRATEGY_A_FAILED_MSG = "Стратегія A (extractor.find) не вдалася: {error}"
    GALLERY_DL_FALLBACK_METADATA_MSG = "Резервні метадані з --get-urls: усього={total}"
    GALLERY_DL_ALL_STRATEGIES_FAILED_MSG = "Усі стратегії отримання метаданих не вдалися"
    GALLERY_DL_FAILED_EXTRACT_IMAGE_INFO_MSG = "Не вдалося витягти інформацію про зображення: {error}"
    GALLERY_DL_JOB_MODULE_NOT_FOUND_MSG = "Модуль gallery_dl.job не знайдено (пошкоджене встановлення?)"
    GALLERY_DL_DOWNLOAD_JOB_NOT_AVAILABLE_MSG = "gallery_dl.job.DownloadJob недоступний у цій збірці"
    GALLERY_DL_SEARCHING_DOWNLOADED_FILES_MSG = "Пошук завантажених файлів у директорії gallery-dl"
    GALLERY_DL_TRYING_FIND_FILES_BY_NAMES_MSG = "Спроба знайти файли за іменами з екстрактора"

    # Sender messages
    SENDER_ERROR_READING_USER_ARGS_MSG = "Помилка читання аргументів користувача для {user_id}: {error}"
    SENDER_FFPROBE_BYPASS_ERROR_MSG = "[FFPROBE BYPASS] Помилка під час обробки відео{video_path}: {error}"
    SENDER_USER_SEND_AS_FILE_ENABLED_MSG = "У користувача {user_id} увімкнено надсилання як файл, надсилаємо як документ"
    SENDER_SEND_VIDEO_TIMED_OUT_MSG = "send_video повторно перевищив час очікування; переходимо до send_document"
    SENDER_CAPTION_TOO_LONG_MSG = "Підпис занадто довгий, пробуємо з мінімальним підписом"
    SENDER_SEND_VIDEO_MINIMAL_CAPTION_TIMED_OUT_MSG = "send_video (мінімальний підпис) перевищив час очікування; переходимо до send_document"
    SENDER_ERROR_SENDING_VIDEO_MINIMAL_CAPTION_MSG = "Помилка надсилання відео з мінімальним підписом: {error}"
    SENDER_ERROR_SENDING_FULL_DESCRIPTION_FILE_MSG = "Помилка надсилання повного файлу опису: {error}"
    SENDER_ERROR_REMOVING_TEMP_DESCRIPTION_FILE_MSG = "Помилка видалення тимчасового файлу опису: {error}"

    # YT-DLP hook messages
    YTDLP_SKIPPING_MATCH_FILTER_MSG = "Пропуск match_filter для домену з NO_FILTER_DOMAINS: {url}"
    YTDLP_CHECKING_EXISTING_YOUTUBE_COOKIES_MSG = "Перевірка наявних YouTube cookies на URL користувача для визначення формату для користувача {user_id}"
    YTDLP_EXISTING_YOUTUBE_COOKIES_WORK_MSG = "Наявні YouTube cookies працюють на URL користувача для визначення формату для користувача {user_id} - використовуємо їх"
    YTDLP_EXISTING_YOUTUBE_COOKIES_FAILED_MSG = "Наявні YouTube cookies не спрацювали на URL користувача, намагаємося отримати нові для визначення формату для користувача {user_id}"
    YTDLP_TRYING_YOUTUBE_COOKIE_SOURCE_MSG = "Пробуємо джерело YouTube cookie {i} для визначення формату для користувача {user_id}"
    YTDLP_YOUTUBE_COOKIES_FROM_SOURCE_WORK_MSG = "YouTube cookies з джерела {i} працюють на URL користувача для визначення формату для користувача {user_id} - збережено до папки користувача"
    YTDLP_YOUTUBE_COOKIES_FROM_SOURCE_DONT_WORK_MSG = "YouTube cookies з джерела {i} не працюють на URL користувача для визначення формату для користувача {user_id}"
    YTDLP_FAILED_DOWNLOAD_YOUTUBE_COOKIES_MSG = "Не вдалося завантажити YouTube cookies з джерела {i} для визначення формату для користувача {user_id}"
    YTDLP_ALL_YOUTUBE_COOKIE_SOURCES_FAILED_MSG = "Усі джерела YouTube cookies не спрацювали для визначення формату для користувача {user_id}, спробуємо без cookies"
    YTDLP_NO_YOUTUBE_COOKIE_SOURCES_CONFIGURED_MSG = "Немає налаштованих джерел YouTube cookies для визначення формату для користувача {user_id}, спробуємо без cookies"
    YTDLP_NO_YOUTUBE_COOKIES_FOUND_MSG = "YouTube cookies не знайдено для визначення формату для користувача {user_id}, намагаємося отримати нові"
    YTDLP_USING_YOUTUBE_COOKIES_ALREADY_VALIDATED_MSG = "Використання YouTube cookies для визначення формату для користувача {user_id} (вже перевірені в меню Always Ask)"
    YTDLP_NO_YOUTUBE_COOKIES_FOUND_ATTEMPTING_RESTORE_MSG = "YouTube cookies не знайдено для визначення формату для користувача {user_id}, намагаємося відновити..."
    YTDLP_COPIED_GLOBAL_COOKIE_FILE_MSG = "Глобальний файл cookie скопійовано до папки користувача {user_id} для визначення формату"
    YTDLP_FAILED_COPY_GLOBAL_COOKIE_FILE_MSG = "Не вдалося скопіювати глобальний файл cookie для користувача {user_id}: {error}"
    YTDLP_USING_NO_COOKIES_FOR_DOMAIN_MSG = "Використання --no-cookies для домену в get_video_formats: {url}"

    # App instance messages
    APP_INSTANCE_NOT_INITIALIZED_MSG = "Застосунок ще не ініціалізовано. Неможливо отримати доступ до {name}"

    # Caption messages
    CAPTION_INFO_OF_VIDEO_MSG = "\n<b>Підпис:</b> <code>{caption}</code>\n<b>ID користувача:</b> <code>{user_id}</code>\n<b>Ім'я користувача:</b> <code>{users_name}</code>\n<b>ID відеофайлу:</b> <code>{video_file_id}</code>"
    CAPTION_ERROR_IN_CAPTION_EDITOR_MSG = "Помилка в caption_editor: {error}"
    CAPTION_UNEXPECTED_ERROR_IN_CAPTION_EDITOR_MSG = "Неочікувана помилка в caption_editor: {error}"
    CAPTION_VIDEO_URL_LINK_MSG = '<a href="{url}">🔗 URL відео</a>{bot_mention}'

    # Database messages
    DB_DATABASE_URL_MISSING_MSG = "FIREBASE_CONF.databaseURL відсутній у конфігурації"
    DB_FIREBASE_ADMIN_INITIALIZED_MSG = "✅ firebase_admin initialized"
    DB_REST_ID_TOKEN_REFRESHED_MSG = "🔁 REST idToken refreshed"
    DB_LOG_FOR_USER_ADDED_MSG = "Лог для користувача додано"
    DB_DATABASE_CREATED_MSG = "Базу даних створено"
    DB_BOT_STARTED_MSG = "Бот запущено"
    DB_RELOAD_CACHE_EVERY_PERSISTED_MSG = "RELOAD_CACHE_EVERY збережено в config.py: {hours}год"
    DB_PLAYLIST_PART_ALREADY_CACHED_MSG = "Частина плейлиста вже в кеші: {path_parts}, пропускаємо"
    DB_GET_CACHED_PLAYLIST_VIDEOS_NO_CACHE_MSG = "get_cached_playlist_videos: кеш не знайдено для жодного варіанту URL/якості, повертаємо порожній словник"
    DB_GET_CACHED_PLAYLIST_COUNT_FAST_COUNT_MSG = "get_cached_playlist_count: швидкий підрахунок для великого діапазону: {cached_count} кешованих відео"
    DB_GET_CACHED_MESSAGE_IDS_NO_CACHE_MSG = "get_cached_message_ids: кеш не знайдено для хешу {url_hash}, якість {quality_key}"
    DB_GET_CACHED_MESSAGE_IDS_NO_CACHE_ANY_VARIANT_MSG = "get_cached_message_ids: кеш не знайдено для жодного варіанту URL, повертаємо None"

    # Database cache auto-reload messages
    DB_AUTO_CACHE_ACCESS_DENIED_MSG = "❌ Доступ заборонено. Лише для адміністратора."
    DB_AUTO_CACHE_RELOADING_UPDATED_MSG = "🔄 Автоматичне перезавантаження кешу Firebase оновлено!\n\n📊 Статус: {status}\n⏰ Розклад: кожні {interval} годин від 00:00\n🕒 Наступне перезавантаження: {next_exec} (через {delta_min} хвилин)"
    DB_AUTO_CACHE_RELOADING_STOPPED_MSG = "🛑 Автоматичне перезавантаження кешу Firebase зупинено!\n\n📊 Статус: ❌ ВИМКНЕНО\n💡 Використовуйте /auto_cache on для повторного увімкнення"
    DB_AUTO_CACHE_INVALID_ARGUMENT_MSG = "❌ Невірний аргумент. Використовуйте /auto_cache on | off | N (1..168)"
    DB_AUTO_CACHE_INTERVAL_RANGE_MSG = "❌ Інтервал має бути від 1 до 168 годин"
    DB_AUTO_CACHE_FAILED_SET_INTERVAL_MSG = "❌ Не вдалося встановити інтервал"
    DB_AUTO_CACHE_INTERVAL_UPDATED_MSG = "⏱️ Інтервал автоматичного перезавантаження кешу Firebase оновлено!\n\n📊 Статус: ✅ УВІМКНЕНО\n⏰ Розклад: кожні {interval} годин від 00:00\n🕒 Наступне перезавантаження: {next_exec} (через {delta_min} хвилин)"
    DB_AUTO_CACHE_RELOADING_STARTED_MSG = "🔄 Автоматичне перезавантаження кешу Firebase запущено!\n\n📊 Статус: ✅ УВІМКНЕНО\n⏰ Розклад: кожні {interval} годин від 00:00\n🕒 Наступне перезавантаження: {next_exec} (через {delta_min} хвилин)"
    DB_AUTO_CACHE_RELOADING_STOPPED_BY_ADMIN_MSG = "🛑 Автоматичне перезавантаження кешу Firebase зупинено!\n\n📊 Статус: ❌ ВИМКНЕНО\n💡 Використовуйте /auto_cache on для повторного увімкнення"
    DB_AUTO_CACHE_RELOAD_ENABLED_LOG_MSG = "Автоматичне перезавантаження УВІМКНЕНО; наступне о {next_exec}"
    DB_AUTO_CACHE_RELOAD_DISABLED_LOG_MSG = "Автоматичне перезавантаження ВИМКНЕНО адміністратором."
    DB_AUTO_CACHE_INTERVAL_SET_LOG_MSG = "Інтервал автоматичного перезавантаження встановлено на {interval}год; наступне о {next_exec}"
    DB_AUTO_CACHE_RELOAD_STARTED_LOG_MSG = "Автоматичне перезавантаження запущено; наступне о {next_exec}"
    DB_AUTO_CACHE_RELOAD_STOPPED_LOG_MSG = "Автоматичне перезавантаження зупинено адміністратором."

    # Database cache messages (console output)
    DB_FIREBASE_CACHE_LOADED_MSG = "✅ Кеш Firebase завантажено: {count} кореневих вузлів"
    DB_FIREBASE_CACHE_NOT_FOUND_MSG = "⚠️ Файл кешу Firebase не знайдено, починаємо з порожнього кешу: {cache_file}"
    DB_FAILED_LOAD_FIREBASE_CACHE_MSG = "❌ Не вдалося завантажити кеш Firebase: {error}"
    DB_FIREBASE_CACHE_RELOADED_MSG = "✅ Кеш Firebase перезавантажено: {count} кореневих вузлів"
    DB_FIREBASE_CACHE_FILE_NOT_FOUND_MSG = "⚠️ Файл кешу Firebase не знайдено: {cache_file}"
    DB_FAILED_RELOAD_FIREBASE_CACHE_MSG = "❌ Не вдалося перезавантажити кеш Firebase: {error}"

    # Database user ban messages
    DB_USER_BANNED_MSG = "🚫 Вас заблоковано в боті!"

    # Always Ask Menu messages
    AA_NO_VIDEO_FORMATS_FOUND_MSG = "❔ Відеоформати не знайдено. Пробуємо завантажувач зображень…"
    AA_FLOOD_WAIT_MSG = "⚠️ Telegram обмежив надсилання повідомлень.\n⏳ Будь ласка, зачекайте: {time_str}\nЩоб оновити таймер, надішліть URL ще 2 рази."
    AA_VLC_IOS_MSG = "🎬 <b><a href=\"https://itunes.apple.com/app/apple-store/id650377962\">VLC Player (iOS)</a></b>\n\n<i>Натисніть кнопку, щоб скопіювати URL потоку, потім вставте його в застосунок VLC</i>"
    AA_VLC_ANDROID_MSG = "🎬 <b><a href=\"https://play.google.com/store/apps/details?id=org.videolan.vlc\">VLC Player (Android)</a></b>\n\n<i>Натисніть кнопку, щоб скопіювати URL потоку, потім вставте його в застосунок VLC</i>"
    AA_ERROR_GETTING_LINK_MSG = "❌ <b>Помилка отримання посилання:</b>\n{error_msg}"
    AA_ERROR_SENDING_FORMATS_MSG = "❌ Помилка надсилання файлу форматів: {error}"
    AA_FAILED_GET_FORMATS_MSG = "❌ Не вдалося отримати формати:\n<code>{output}</code>"
    AA_PROCESSING_WAIT_MSG = "🔎 Аналіз... (зачекайте 6 сек)"
    AA_PROCESSING_MSG = "🔎 Аналіз..."
    AA_TAG_FORBIDDEN_CHARS_MSG = "❌ Тег #{wrong} містить заборонені символи. Дозволено лише літери, цифри та _.\nБудь ласка, використовуйте: {example}"

    # Helper limitter messages
    HELPER_ADMIN_RIGHTS_REQUIRED_MSG = "❗️ Для роботи в групі боту потрібні права адміністратора. Будь ласка, зробіть бота адміном цієї групи."

    # URL extractor messages
    URL_EXTRACTOR_WELCOME_MSG = "Привіт, {first_name},\n \n<i>Цей бот🤖 може завантажувати будь-які відео безпосередньо в telegram.😊 Щоб дізнатися більше, натисніть <b>/help</b></i> 👈\n\n<blockquote>P.S. Завантаження 🔞NSFW контенту та файлів із ☁️Cloud Storage є платним! 1⭐️ = $0.02</blockquote>\n<blockquote>P.P.S. ‼️ Не відписуйтеся від каналу - інакше отримаєте бан на використання бота ⛔️</blockquote>\n \n {credits}"
    URL_EXTRACTOR_NO_FILES_TO_REMOVE_MSG = "🗑 Немає файлів для видалення."
    URL_EXTRACTOR_ALL_FILES_REMOVED_MSG = "🗑 Усі файли успішно видалено!\n\nВидалені файли:\n{files_list}"

    # Video extractor messages
    VIDEO_EXTRACTOR_WAIT_DOWNLOAD_MSG = "⏰ ЗАЧЕКАЙТЕ, ДОКИ ЗАВЕРШИТЬСЯ ВАШЕ ПОПЕРЕДНЄ ЗАВАНТАЖЕННЯ"

    # Helper messages
    HELPER_APP_INSTANCE_NONE_MSG = "Екземпляр застосунку дорівнює None в check_user"
    HELPER_CHECK_FILE_SIZE_LIMIT_INFO_DICT_NONE_MSG = "check_file_size_limit: info_dict дорівнює None, дозволяємо завантаження"
    HELPER_CHECK_SUBS_LIMITS_INFO_DICT_NONE_MSG = "check_subs_limits: info_dict дорівнює None, дозволяємо вбудовування субтитрів"
    HELPER_CHECK_SUBS_LIMITS_CHECKING_LIMITS_MSG = "check_subs_limits: перевірка лімітів - max_quality={max_quality}p, max_duration={max_duration}s, max_size={max_size}MB"
    HELPER_CHECK_SUBS_LIMITS_INFO_DICT_KEYS_MSG = "check_subs_limits: ключі info_dict: {keys}"
    HELPER_SUBTITLE_EMBEDDING_SKIPPED_DURATION_MSG = "Вбудовування субтитрів пропущено: тривалість {duration}с перевищує ліміт {max_duration}с"
    HELPER_SUBTITLE_EMBEDDING_SKIPPED_SIZE_MSG = "Вбудовування субтитрів пропущено: розмір {size_mb:.2f}MB перевищує ліміт {max_size}MB"
    HELPER_SUBTITLE_EMBEDDING_SKIPPED_QUALITY_MSG = "Вбудовування субтитрів пропущено: якість {width}x{height} (мін. сторона {min_side}p) перевищує ліміт {max_quality}p"
    HELPER_COMMAND_TYPE_TIKTOK_MSG = "TikTok"
    HELPER_COMMAND_TYPE_INSTAGRAM_MSG = "Instagram"
    HELPER_COMMAND_TYPE_PLAYLIST_MSG = "плейлист"
    HELPER_RANGE_LIMIT_EXCEEDED_MSG = "❗️ Перевищено ліміт діапазону для {service}: {count} (максимум {max_count}).\n\nВикористайте одну з цих команд, щоб завантажити максимальну кількість доступних файлів:\n\n<code>{suggested_command_url_format}</code>\n\n"
    HELPER_RANGE_LIMIT_EXCEEDED_LOG_MSG = "❗️ Перевищено ліміт діапазону для {service}: {count} (максимум {max_count})\nID користувача: {user_id}"

    # Handler registry messages

    # Download status messages

    # POT helper messages
    HELPER_POT_PROVIDER_DISABLED_MSG = "Провайдер PO токена вимкнено в конфігурації"
    HELPER_POT_URL_NOT_YOUTUBE_MSG = "URL {url} не є доменом YouTube, пропускаємо PO токен"
    HELPER_POT_PROVIDER_NOT_AVAILABLE_MSG = "Провайдер PO токена недоступний за адресою {base_url}, переходимо до стандартного витягування YouTube"
    HELPER_POT_PROVIDER_CACHE_CLEARED_MSG = "Кеш провайдера PO токена очищено, перевіримо доступність під час наступного запиту"
    HELPER_POT_GENERIC_ARGS_MSG = "generic:impersonate=chrome,youtubetab:skip=authcheck"

    # Safe messenger messages
    HELPER_APP_INSTANCE_NOT_AVAILABLE_MSG = "Екземпляр застосунку ще недоступний"
    HELPER_USER_NAME_MSG = "Користувач"
    HELPER_FLOOD_WAIT_DETECTED_SLEEPING_MSG = "Виявлено таймер флуду, чекаємо {wait_seconds} секунд"
    HELPER_FLOOD_WAIT_DETECTED_COULDNT_EXTRACT_MSG = "Виявлено таймер флуду, але не вдалося визначити час, чекаємо {retry_delay} секунд"
    HELPER_MSG_SEQNO_ERROR_DETECTED_MSG = "Виявлено помилку msg_seqno, чекаємо {retry_delay} секунд"
    HELPER_MESSAGE_ID_INVALID_MSG = "MESSAGE_ID_INVALID"
    HELPER_MESSAGE_DELETE_FORBIDDEN_MSG = "MESSAGE_DELETE_FORBIDDEN"

    # Proxy helper messages
    HELPER_PROXY_CONFIG_INCOMPLETE_MSG = "Конфігурація проксі неповна, використовуємо пряме з'єднання"
    HELPER_PROXY_COOKIE_PATH_MSG = "users/{user_id}/cookie.txt"

    # URL extractor messages
    URL_EXTRACTOR_HELP_CLOSE_BUTTON_MSG = "🔚Закрити"
    URL_EXTRACTOR_ADD_GROUP_CLOSE_BUTTON_MSG = "🔚Закрити"
    URL_EXTRACTOR_COOKIE_ARGS_YOUTUBE_MSG = "youtube"
    URL_EXTRACTOR_COOKIE_ARGS_TIKTOK_MSG = "tiktok"
    URL_EXTRACTOR_COOKIE_ARGS_INSTAGRAM_MSG = "instagram"
    URL_EXTRACTOR_COOKIE_ARGS_TWITTER_MSG = "twitter"
    URL_EXTRACTOR_COOKIE_ARGS_CUSTOM_MSG = "custom"
    URL_EXTRACTOR_SAVE_AS_COOKIE_HINT_CLOSE_BUTTON_MSG = "🔚Закрити"
    URL_EXTRACTOR_CLEAN_LOGS_FILE_REMOVED_MSG = "🗑 Файл логів видалено."
    URL_EXTRACTOR_CLEAN_TAGS_FILE_REMOVED_MSG = "🗑 Файл тегів видалено."
    URL_EXTRACTOR_CLEAN_FORMAT_FILE_REMOVED_MSG = "🗑 Файл формату видалено."
    URL_EXTRACTOR_CLEAN_SPLIT_FILE_REMOVED_MSG = "🗑 Файл розділення видалено."
    URL_EXTRACTOR_CLEAN_MEDIAINFO_FILE_REMOVED_MSG = "🗑 Файл Mediainfo видалено."
    URL_EXTRACTOR_CLEAN_SUBS_SETTINGS_REMOVED_MSG = "🗑 Налаштування субтитрів видалено."
    URL_EXTRACTOR_CLEAN_KEYBOARD_SETTINGS_REMOVED_MSG = "🗑 Налаштування клавіатури видалено."
    URL_EXTRACTOR_CLEAN_ARGS_SETTINGS_REMOVED_MSG = "🗑 Налаштування Args видалено."
    URL_EXTRACTOR_CLEAN_NSFW_SETTINGS_REMOVED_MSG = "🗑 Налаштування NSFW видалено."
    URL_EXTRACTOR_CLEAN_PROXY_SETTINGS_REMOVED_MSG = "🗑 Налаштування проксі видалено."
    URL_EXTRACTOR_CLEAN_FLOOD_WAIT_SETTINGS_REMOVED_MSG = "🗑 Налаштування Flood wait видалено."
    URL_EXTRACTOR_VID_HELP_CLOSE_BUTTON_MSG = "🔚Закрити"
    URL_EXTRACTOR_VID_HELP_TITLE_MSG = "🎬 Команда завантаження відео"
    URL_EXTRACTOR_VID_HELP_USAGE_MSG = "Використання: <code>/vid URL</code>"
    URL_EXTRACTOR_VID_HELP_EXAMPLES_MSG = "Приклади:"
    URL_EXTRACTOR_VID_HELP_EXAMPLE_1_MSG = "• <code>/vid 3-7 https://youtube.com/playlist?list=123abc</code> (прямий порядок)\n• <code>/vid -3-7 https://youtube.com/playlist?list=123abc</code> (зворотний порядок)"
    URL_EXTRACTOR_VID_HELP_ALSO_SEE_MSG = "Дивіться також: /audio, /img, /help, /playlist, /settings"
    URL_EXTRACTOR_ADD_GROUP_USER_CLOSED_MSG = "User {user_id} closed add_bot_to_group command"

    # YouTube messages
    YOUTUBE_FAILED_EXTRACT_ID_MSG = "Не вдалося витягти YouTube ID"
    YOUTUBE_FAILED_DOWNLOAD_THUMBNAIL_MSG = "Не вдалося завантажити мініатюру або вона занадто велика"

    # Thumbnail downloader messages

    # Commands messages

    # Always Ask menu callback messages
    AA_CHOOSE_AUDIO_LANGUAGE_MSG = "Виберіть мову аудіо"
    AA_NO_SUBTITLES_DETECTED_MSG = "Субтитри не виявлено"
    AA_CHOOSE_SUBTITLE_LANGUAGE_MSG = "Виберіть мову субтитрів"

    # Gallery-dl error type messages
    GALLERY_DL_AUTH_ERROR_MSG = "Помилка автентифікації"
    GALLERY_DL_ACCOUNT_NOT_FOUND_MSG = "Акаунт не знайдено"
    GALLERY_DL_ACCOUNT_UNAVAILABLE_MSG = "Акаунт недоступний"
    GALLERY_DL_RATE_LIMIT_EXCEEDED_MSG = "Перевищено ліміт запитів"
    GALLERY_DL_NETWORK_ERROR_MSG = "Помилка мережі"
    GALLERY_DL_CONTENT_UNAVAILABLE_MSG = "Контент недоступний"
    GALLERY_DL_GEOGRAPHIC_RESTRICTIONS_MSG = "Географічні обмеження"
    GALLERY_DL_VERIFICATION_REQUIRED_MSG = "Потрібна перевірка"
    GALLERY_DL_POLICY_VIOLATION_MSG = "Порушення політики"
    GALLERY_DL_UNKNOWN_ERROR_MSG = "Невідома помилка"
    GALLERY_DL_INSTAGRAM_AUTH_ERROR_MSG = "❌ Instagram вимагає автентифікації.\n\n🔐 <b>Рішення:</b>\n1. Увійдіть в Instagram через браузер\n2. Скопіюйте cookies у файл <code>users/{user_id}/cookie.txt</code>\n3. Спробуйте ще раз\n\n💡 <b>Альтернатива:</b> Використовуйте публічні дописи або історії"

    # Download started message (used in both audio and video downloads)
    DOWNLOAD_STARTED_MSG = "<b>▶️ Завантаження розпочато</b>"

    # Split command constants
    SPLIT_CLOSE_BUTTON_MSG = "🔚Закрити"

    # Always ask menu constants

    # Search command constants

    # List command constants

    # Magic.py messages
    MAGIC_VID_HELP_TITLE_MSG = "<b>🎬 Команда завантаження відео</b>\n\n"
    MAGIC_VID_HELP_USAGE_MSG = "Використання: <code>/vid URL</code>\n\n"
    MAGIC_VID_HELP_EXAMPLES_MSG = "<b>Приклади:</b>\n"
    MAGIC_VID_HELP_EXAMPLE_1_MSG = "• <code>/vid https://youtube.com/watch?v=123abc</code>\n"
    MAGIC_VID_HELP_EXAMPLE_2_MSG = "• <code>/vid https://youtube.com/playlist?list=123abc*1*5</code>\n"
    MAGIC_VID_HELP_EXAMPLE_3_MSG = "• <code>/vid 3-7 https://youtube.com/playlist?list=123abc</code>\n\n"
    MAGIC_VID_HELP_ALSO_SEE_MSG = "Дивіться також: /audio, /img, /help, /playlist, /settings"

    # Flood limit messages
    FLOOD_LIMIT_TRY_LATER_FALLBACK_MSG = "⏳ Ліміт флуду. Спробуйте пізніше."

    # Cookie command usage messages
    COOKIE_COMMAND_USAGE_MSG = """<b>🍪 Використання команди Cookie</b>

<code>/cookie</code> - Показати меню cookie
<code>/cookie youtube</code> - Завантажити YouTube cookies
<code>/cookie instagram</code> - Завантажити Instagram cookies
<code>/cookie tiktok</code> - Завантажити TikTok cookies
<code>/cookie x</code> або <code>/cookie twitter</code> - Завантажити Twitter/X cookies
<code>/cookie facebook</code> - Завантажити Facebook cookies
<code>/cookie custom</code> - Показати інструкції щодо користувацьких cookies

<i>Доступні сервіси залежать від конфігурації бота.</i>"""

    # Cookie cache messages
    COOKIE_FILE_REMOVED_CACHE_CLEARED_MSG = "🗑 Файл cookie видалено та кеш очищено."

    # Subtitles Command Messages
    SUBS_PREV_BUTTON_MSG = "⬅️ Попер."
    SUBS_BACK_BUTTON_MSG = "🔙Назад"
    SUBS_OFF_BUTTON_MSG = "🚫 ВИМК"
    SUBS_SET_LANGUAGE_MSG = "• <code>/subs ru</code> - встановити мову"
    SUBS_SET_LANGUAGE_AUTO_MSG = "• <code>/subs ru auto</code> - встановити мову з AUTO/TRANS"
    SUBS_VALID_OPTIONS_MSG = "Допустимі опції:"

    # Settings Command Messages
    SETTINGS_LANGUAGE_BUTTON_MSG = "🌍 МОВА"
    SETTINGS_DEV_GITHUB_BUTTON_MSG = "🛠 GitHub автора"
    SETTINGS_CONTR_GITHUB_BUTTON_MSG = "🛠 GitHub розробника"
    SETTINGS_CLEAN_BUTTON_MSG = "🧹 ОЧИЩЕННЯ"
    SETTINGS_COOKIES_BUTTON_MSG = "🍪 COOKIES"
    SETTINGS_MEDIA_BUTTON_MSG = "🎞 МЕДІА"
    SETTINGS_INFO_BUTTON_MSG = "📖 ІНФО"
    SETTINGS_MORE_BUTTON_MSG = "⚙️ ЩЕ"
    SETTINGS_COOKIES_ONLY_BUTTON_MSG = "🍪 Лише cookies"
    SETTINGS_LOGS_BUTTON_MSG = "📃 Логи "
    SETTINGS_TAGS_BUTTON_MSG = "#️⃣ Теги"
    SETTINGS_FORMAT_BUTTON_MSG = "📼 Формат"
    SETTINGS_SPLIT_BUTTON_MSG = "✂️ Розділення"
    SETTINGS_MEDIAINFO_BUTTON_MSG = "📊 Mediainfo"
    SETTINGS_SUBTITLES_BUTTON_MSG = "💬 Субтитри"
    SETTINGS_KEYBOARD_BUTTON_MSG = "🎹 Клавіатура"
    SETTINGS_ARGS_BUTTON_MSG = "⚙️ Аргументи"
    SETTINGS_NSFW_BUTTON_MSG = "🔞 NSFW"
    SETTINGS_PROXY_BUTTON_MSG = "🌎 Проксі"
    SETTINGS_FLOOD_WAIT_BUTTON_MSG = "🔄 Таймер флуду"
    SETTINGS_ALL_FILES_BUTTON_MSG = "🗑  Усі файли"
    SETTINGS_DOWNLOAD_COOKIE_BUTTON_MSG = "📥 /cookie - Завантажити мої 5 cookies"
    SETTINGS_COOKIES_FROM_BROWSER_BUTTON_MSG = "🌐 /cookies_from_browser - Отримати YT-cookie з браузера"
    SETTINGS_CHECK_COOKIE_BUTTON_MSG = "🔎 /check_cookie - Перевірити ваш файл cookie"
    SETTINGS_SAVE_AS_COOKIE_BUTTON_MSG = "🔖 /save_as_cookie - Завантажити власні cookie"
    SETTINGS_FORMAT_CMD_BUTTON_MSG = "📼 /format - Змінити якість і формат"
    SETTINGS_MEDIAINFO_CMD_BUTTON_MSG = "📊 /mediainfo - Увімкнути/вимкнути MediaInfo"
    SETTINGS_SPLIT_CMD_BUTTON_MSG = "✂️ /split - Змінити розмір частини розділення відео"
    SETTINGS_AUDIO_CMD_BUTTON_MSG = "🎧 /audio - Завантажити відео як аудіо"
    SETTINGS_SUBS_CMD_BUTTON_MSG = "💬 /subs - Налаштування мови субтитрів"
    SETTINGS_PLAYLIST_CMD_BUTTON_MSG = "⏯️ /playlist - Як завантажувати плейлисти"
    SETTINGS_IMG_CMD_BUTTON_MSG = "🖼 /img - Завантажувати зображення через gallery-dl"
    SETTINGS_TAGS_CMD_BUTTON_MSG = "#️⃣ /tags - Показати ваші #теги"
    SETTINGS_HELP_CMD_BUTTON_MSG = "🆘 /help - Отримати інструкції"
    SETTINGS_USAGE_CMD_BUTTON_MSG = "📃 /usage - Показати ваші логи"
    SETTINGS_PLAYLIST_HELP_CMD_BUTTON_MSG = "⏯️ /playlist - Довідка щодо плейлистів"
    SETTINGS_ADD_BOT_CMD_BUTTON_MSG = "🤖 /add_bot_to_group - інструкція"
    SETTINGS_LINK_CMD_BUTTON_MSG = "🔗 /link - Отримати прямі посилання на відео"
    SETTINGS_PROXY_CMD_BUTTON_MSG = "🌍 /proxy - Увімкнути/вимкнути проксі"
    SETTINGS_KEYBOARD_CMD_BUTTON_MSG = "🎹 /keyboard - Розкладка клавіатури"
    SETTINGS_SEARCH_CMD_BUTTON_MSG = "🔍 /search - Помічник вбудованого пошуку"
    SETTINGS_ARGS_CMD_BUTTON_MSG = "⚙️ /args - аргументи yt-dlp"
    SETTINGS_NSFW_CMD_BUTTON_MSG = "🔞 /nsfw - Налаштування розмиття NSFW"
    SETTINGS_CLEAN_OPTIONS_MSG = "<b>🧹 Опції очищення</b>\n\nВиберіть, що очистити:"
    SETTINGS_MOBILE_ACTIVATE_SEARCH_MSG = "📱 Мобільний: Активувати @vid пошук"

    # Search Command Messages
    SEARCH_MOBILE_ACTIVATE_SEARCH_MSG = "📱 Мобільний: Активувати @vid пошук"

    # Keyboard Command Messages
    KEYBOARD_OFF_BUTTON_MSG = "🔴 ВИМК"
    KEYBOARD_FULL_BUTTON_MSG = "🔣 ПОВНА"
    KEYBOARD_1X3_BUTTON_MSG = "📱 1x3"
    KEYBOARD_2X3_BUTTON_MSG = "📱 2x3"

    # Image Command Messages
    IMAGE_URL_CAPTION_MSG = "🔗[URL зображень]({url})"
    IMAGE_ERROR_MSG = "❌ Помилка: {str(e)}"

    # Format Command Messages
    FORMAT_BACK_BUTTON_MSG = "🔙Назад"
    FORMAT_CUSTOM_FORMAT_MSG = "• <code>/format &lt;format_string&gt;</code> - користувацький формат"
    FORMAT_720P_MSG = "• <code>/format 720</code> - якість 720p"
    FORMAT_4K_MSG = "• <code>/format 4k</code> - якість 4K"
    FORMAT_8K_MSG = "• <code>/format 8k</code> - якість 8K"
    FORMAT_ID_MSG = "• <code>/format id 401</code> - конкретний ID формату"
    FORMAT_ASK_MSG = "• <code>/format ask</code> - завжди показувати меню"
    FORMAT_BEST_MSG = "• <code>/format best</code> - bv+ba/найкраща якість"
    FORMAT_ALWAYS_ASK_BUTTON_MSG = "❓ Завжди питати (меню + кнопки)"
    FORMAT_OTHERS_BUTTON_MSG = "🎛 Інші (144p - 4320p)"
    FORMAT_4K_PC_BUTTON_MSG = "💻4k (найкраще для PC/Mac Telegram)"
    FORMAT_FULLHD_MOBILE_BUTTON_MSG = "📱FullHD (найкраще для мобільного Telegram)"
    FORMAT_BESTVIDEO_BUTTON_MSG = "📈Bestvideo+Bestaudio (МАКС якість)"
    FORMAT_CUSTOM_BUTTON_MSG = "🎚 Користувацький (введіть свій)"

    # Cookies Command Messages
    COOKIES_YOUTUBE_BUTTON_MSG = "📺 YouTube (1-{max})"
    COOKIES_FROM_BROWSER_BUTTON_MSG = "🌐 З браузера"
    COOKIES_TWITTER_BUTTON_MSG = "🐦 Twitter/X"
    COOKIES_TIKTOK_BUTTON_MSG = "🎵 TikTok"
    COOKIES_VK_BUTTON_MSG = "📘 Vkontakte"
    COOKIES_INSTAGRAM_BUTTON_MSG = "📷 Instagram"
    COOKIES_YOUR_OWN_BUTTON_MSG = "📝 Ваші власні"

    # Args Command Messages
    ARGS_INPUT_TIMEOUT_MSG = "⏰ Режим введення автоматично закрито через неактивність (5 хвилин)."
    ARGS_RESET_ALL_BUTTON_MSG = "🔄 Скинути все"
    ARGS_VIEW_CURRENT_BUTTON_MSG = "📋 Переглянути поточні"
    ARGS_BACK_BUTTON_MSG = "🔙 Назад"
    ARGS_FORWARD_TEMPLATE_MSG = "\n---\n\n<i>Перешліть це повідомлення в «Збережене», щоб зберегти ці налаштування як шаблон.</i> \n\n<i>Перешліть це повідомлення назад сюди, щоб застосувати ці налаштування.</i>"
    ARGS_NO_SETTINGS_MSG = "📋 Поточні аргументи yt-dlp:\n\nНемає налаштованих користувацьких параметрів.\n\n---\n\n<i>Перешліть це повідомлення в «Збережене», щоб зберегти ці налаштування як шаблон.</i> \n\n<i>Перешліть це повідомлення назад сюди, щоб застосувати ці налаштування.</i>"
    ARGS_CURRENT_ARGUMENTS_MSG = "📋 Поточні аргументи yt-dlp:\n\n"
    ARGS_EXPORT_SETTINGS_BUTTON_MSG = "📤 Експорт налаштувань"
    ARGS_SETTINGS_READY_MSG = "Налаштування готові до експорту! Перешліть це повідомлення в «Збережене», щоб зберегти їх."
    ARGS_CURRENT_ARGUMENTS_HEADER_MSG = "📋 Поточні аргументи yt-dlp:"
    ARGS_FAILED_RECOGNIZE_MSG = "❌ Не вдалося розпізнати налаштування в повідомленні. Переконайтеся, що ви надіслали правильний шаблон налаштувань."
    ARGS_SUCCESSFULLY_IMPORTED_MSG = "✅ Налаштування успішно імпортовано!\n\nЗастосовано параметрів: {applied_count}\n\n"
    ARGS_KEY_SETTINGS_MSG = "Ключові налаштування:\n"
    ARGS_ERROR_SAVING_MSG = "❌ Помилка збереження імпортованих налаштувань."
    ARGS_ERROR_IMPORTING_MSG = "❌ Сталася помилка під час імпорту налаштувань."

    # Cookie command menu messages
    COOKIE_MENU_TITLE_MSG = "🍪 <b>Завантаження файлів Cookie</b>"
    COOKIE_MENU_DESCRIPTION_MSG = "Виберіть сервіс для завантаження файлу cookie."
    COOKIE_MENU_SAVE_INFO_MSG = "Файли cookie буде збережено як cookie.txt у вашій папці."
    COOKIE_MENU_TIP_HEADER_MSG = "Порада: Ви також можете використати пряму команду:"
    COOKIE_MENU_TIP_YOUTUBE_MSG = "• <code>/cookie youtube</code> – завантажити та перевірити cookies"
    COOKIE_MENU_TIP_YOUTUBE_INDEX_MSG = "• <code>/cookie youtube 1</code> – використати конкретне джерело за індексом (1–{max_index})"
    COOKIE_MENU_TIP_VERIFY_MSG = "Потім перевірте за допомогою <code>/check_cookie</code> (тестує на RickRoll)."

    # Subs command button messages
    SUBS_ALWAYS_ASK_BUTTON_MSG = "Завжди питати"
    SUBS_AUTO_TRANS_BUTTON_MSG = "АВТО/ПЕРЕКЛАД"

    # Always Ask menu button messages
    ALWAYS_ASK_LINK_BUTTON_MSG = "🔗Посилання"
    ALWAYS_ASK_WATCH_BUTTON_MSG = "👁Дивитися"

    # Audio upload completion messages
    AUDIO_PARTIALLY_COMPLETED_MSG = "⚠️ Частково завершено - завантажено {successful_uploads}/{total_files} аудіофайлів."
    AUDIO_SUCCESSFULLY_COMPLETED_MSG = "✅ Аудіо успішно завантажено та надіслано - завантажено файлів: {total_files}."

    # TikTok private account messages
    TIKTOK_PRIVATE_ACCOUNT_MSG = (
        "🔒 <b>Приватний TikTok акаунт</b>\n\n"
        "Цей TikTok акаунт приватний або всі відео приватні.\n\n"
        "<b>💡 Рішення:</b>\n"
        "1. Підпишіться на акаунт @{username}\n"
        "2. Надішліть боту свої cookies за допомогою команди <code>/cookie</code>\n"
        "3. Спробуйте ще раз\n\n"
        "<b>Після оновлення cookies спробуйте ще раз!</b>"
    )

    #######################################################
    DOWNLOAD_QUEUED_MSG = "⏳ Зараз триває інше завантаження. Ваше посилання в черзі й почнеться автоматично."
    CATCHUP_SCANNING_MSG = "🔎 Перевіряю останні {count} повідомлень на пропущені посилання..."
    CATCHUP_NOTHING_MSG = "✅ Пропущених посилань не знайдено."
    CATCHUP_PROGRESS_MSG = "🔄 Пропущені посилання: {done}/{total}"
    CATCHUP_DONE_MSG = "✅ Оброблено пропущених посилань: {total}"
    CATCHUP_ERROR_MSG = "❌ Не вдалося наздогнати пропущене: {error}"
    CATCHUP_ADMIN_ONLY_MSG = "⛔ /catchup працює в групах і лише для адмінів бота."
    CATCHUP_ALREADY_RUNNING_MSG = "⏳ Перевірка пропущеного вже триває в цьому чаті."
    GROUP_PAUSED_MSG = "⏸ Перекур: посилання не качаю до /resume."
    GROUP_PAUSED_FOR_MSG = "⏸ Перекур: посилання не качаю до {time}. /resume, щоб повернути раніше."
    GROUP_RESUMED_MSG = "▶️ Знову в ділі: посилання качаються."
    GROUP_LINKS_ON_MSG = "🔗 Посилання тут качаються. /links off: тільки балачки, без скачування."
    GROUP_LINKS_OFF_MSG = "🔕 Посилання тут не качаються, бот тільки балакає. /links on: знову качати."

    # AI-агент, /stop, помилки скачування в групах
    STOP_DONE_MSG = "⏹ Зупинив, далі не качаю."
    STOP_IDLE_MSG = "⏹ Зараз нічого не качаю."
    AGENT_TRYING_MSG = "🔧 Стандартно не вийшло, пробую інакше…"
    AGENT_GAVE_UP_MSG = "Не вийшло, хоч я й старався 🙃"
    AGENT_NEW_RECIPE_MSG = "🧪 Агент записав новий рецепт\n{recipe}"
    AGENT_RECIPE_MSG = "#{id} {site} ✅{ok} ❌{fail}\n  проблема: {problem}\n  кроки: {steps}"
    AGENT_RECIPE_NOTE_MSG = "\n  нотатка: {note}"
    AGENT_RECIPES_MSG = "🧪 Рецепти агента:\n\n{recipes}"
    AGENT_RECIPES_EMPTY_MSG = "🧪 Агент ще нічого не записав."
    AGENT_RECIPE_DELETED_MSG = "🗑 Видалив."
    AGENT_RECIPE_NOT_FOUND_MSG = "Нема такого рецепта."
    AGENT_SANDBOX_OFF_MSG = "\n\n(пісочниця Python недоступна)"
    ERROR_PRIVATE_PHRASES = ["🔒 Відео закрите, його бачать тільки автор і друзі. Відкриють, і я скачаю."]
    ERROR_REMOVED_PHRASES = ["🚫 Схоже, відео видалили або заблокували. Є інше посилання? Скачаю."]
    ERROR_LOGIN_PHRASES = ["😅 Цей ролик сайт мені зараз не віддає. Спробуйте за годинку, а інші посилання кидайте, качаю.",
                           "🙈 Тут вперлись і не віддають саме це відео. Не здаюсь: спробую пізніше, решту качаю як завжди.",
                           "😤 Сайт сьогодні жадібний на це відео. Киньте ще раз трохи згодом або інше посилання."]
    ERROR_OTHER_PHRASES = ["⚠️ Це відео не піддалося. Киньте ще раз за хвилину або інше посилання, спробую знову.",
                           "😬 З цим відео щось не склалось. Спробуйте ще раз трохи згодом."]

    # Added by the UI review: keys the code uses
    LANG_INVALID_ARGUMENT_MSG = "❌ Невідомий код мови. Доступні: en, uk, ru, ar, in, zh, ja"
    RATE_LIMIT_EXCEEDED_MSG = "⏳ Забагато запитів. Зачекайте трохи."
    GROUP_LINKS_ADMIN_ONLY_MSG = "⛔ Вмикати й вимикати скачування можуть тільки адміни."
    GROUP_SETTINGS_ADMINS_ONLY_MSG = "⛔ Налаштування бота тут змінюють тільки адміни."
    NSFW_STATUS_BLURRED_MSG = "розмивається"
    NSFW_STATUS_NOT_BLURRED_MSG = "не розмивається"
