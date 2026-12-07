"""
Classification of yt-dlp error texts for the user-facing error message.

The download paths used to answer every failure with "check if your site is supported /
you may need a cookie / /clean". That advice is wrong for:
  - permanent errors (video removed, private, terminated account, empty download):
    no cookie or retry turns them into a success;
  - YouTube refusing the media request with HTTP 403 after the metadata was already
    extracted (po-token / SABR throttling): a temporary server-side block.

yt-dlp has no stable error codes, so matching is done on lower-cased message fragments.
"""
import re

PERMANENT_INDICATORS = (
    ("video unavailable", "VIDEO_UNAVAILABLE", "Video is not available or has been removed"),
    ("this video is not available", "VIDEO_UNAVAILABLE", "Video is not available or has been removed"),
    ("this video has been removed", "VIDEO_REMOVED", "Video has been removed"),
    ("has been removed", "VIDEO_REMOVED", "Video has been removed"),
    ("removed for violating", "VIDEO_REMOVED", "Video has been removed for violating the site's rules"),
    ("account associated with this video has been terminated", "ACCOUNT_TERMINATED",
     "The uploader's account has been terminated"),
    ("no longer available", "VIDEO_UNAVAILABLE", "Video is no longer available"),
    ("premieres in", "PREMIERE_NOT_STARTED", "This is a premiere that has not started yet"),
    ("this live event will begin", "LIVE_NOT_STARTED", "This live stream has not started yet"),
    ("the downloaded file is empty", "EMPTY_DOWNLOAD", "The server returned an empty file"),
)

# Fragments meaning the "unavailable" text is really a geo block or a bot check,
# which proxies / cookies CAN fix: never treat those as permanent.
_NOT_PERMANENT = (
    "your country", "geo", "not made this video available in your", "sign in to confirm",
    "not a bot", "confirm your age", "members-only", "join this channel", "private video",
)

_HTTP_403_RE = re.compile(r"http error 403")


def _lower(text):
    return str(text or "").lower()


def permanent_error(error_text):
    """(code, description) for a permanent failure, else None."""
    low = _lower(error_text)
    if any(k in low for k in _NOT_PERMANENT):
        return None
    for fragment, code, description in PERMANENT_INDICATORS:
        if fragment in low:
            return code, description
    return None


def is_temporary_access_block(error_text, url=None):
    """YouTube refused the media request (HTTP 403 / 'try again later') - a temporary block."""
    if url is not None:
        try:
            from URL_PARSERS.youtube import is_youtube_url
            if not is_youtube_url(url):
                return False
        except Exception:
            return False
    low = _lower(error_text)
    return bool(_HTTP_403_RE.search(low)) or "try again later" in low


def special_error(error_text, url=None):
    """
    (code, description) when the generic "site unsupported / add a cookie" advice must
    not be shown, else None.
    """
    found = permanent_error(error_text)
    if found:
        return found
    if url is not None and is_temporary_access_block(error_text, url):
        return ("YOUTUBE_TEMPORARILY_LIMITED",
                "YouTube is temporarily limiting downloads from this server. Please try again in a few minutes")
    return None
