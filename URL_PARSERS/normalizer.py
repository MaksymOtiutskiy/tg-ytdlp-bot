import re
from urllib.parse import urlparse, parse_qs, urlunparse, urlencode, unquote
from URL_PARSERS.tiktok import get_clean_url_for_tagging
from HELPERS.logger import logger
from CONFIG.config import Config

def normalize_url_for_cache(url: str) -> str:
    """
    Normalizes URLs for caching based on a set of specific rules,
    removing all non-essential query parameters.
    For youtube.com (without www) leave as is, for youtu.be always without www and without query.
    """
    if not isinstance(url, str):
        return ''

    original_url = url
    url = extract_real_url_if_google(url)
    clean_url = get_clean_url_for_tagging(url)
    parsed = urlparse(clean_url)
    domain = parsed.netloc.lower()
    path = parsed.path
    query_params = parse_qs(parsed.query)

    # --- YouTube/youtu.be: always from www.youtube.com and youtu.be ---
    if domain in ('youtube.com', 'www.youtube.com'):
        domain = 'www.youtube.com'
    if domain in ('youtu.be', 'www.youtu.be'):
        domain = 'youtu.be'

    # Pornhub: keep full path and query parameters for unique video identification
    if domain.endswith('.pornhub.com'):
        base_domain = 'pornhub.com'
        result = urlunparse((parsed.scheme, base_domain, path, parsed.params, parsed.query, parsed.fragment))
        logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (pornhub)")
        return result

    # TikTok: always strip all params, keep only path
    if 'tiktok.com' in domain:
        result = urlunparse((parsed.scheme, domain, path, '', '', ''))
        logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (tiktok)")
        return result

    # Shorts and youtu.be: always strip all params
    if ("youtube.com" in domain and path.startswith('/shorts/')):
        result = urlunparse((parsed.scheme, domain, path, '', '', ''))
        logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (shorts)")
        return result
    if domain == 'youtu.be':
        # For youtu.be always remove query
        result = urlunparse((parsed.scheme, domain, path, '', '', ''))
        logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (youtu.be)")
        return result

    # /watch: only v
    if 'youtube.com' in domain and path == '/watch':
        v = None
        if 'v' in query_params:
            v = query_params['v'][0]
            # Fix: If v contains ? or &, only match up to those characters
            v = v.split('?')[0].split('&')[0]
        if v:
            new_query = urlencode({'v': v}, doseq=True)
            result = urlunparse((parsed.scheme, domain, path, '', new_query, ''))
            logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (watch)")
            return result
        result = urlunparse((parsed.scheme, domain, path, '', '', ''))
        logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (watch no v)")
        return result
    # /playlist: list only
    if 'youtube.com' in domain and path == '/playlist':
        if 'list' in query_params:
            new_query = urlencode({'list': query_params['list']}, doseq=True)
            result = urlunparse((parsed.scheme, domain, path, '', new_query, ''))
            logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (playlist)")
            return result
        result = urlunparse((parsed.scheme, domain, path, '', '', ''))
        logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (playlist no list)")
        return result
    # /embed: playlist only
    if 'youtube.com' in domain and path.startswith('/embed/'):
        allowed_params = {k: v for k, v in query_params.items() if k == 'playlist'}
        new_query = urlencode(allowed_params, doseq=True)
        result = urlunparse((parsed.scheme, domain, path, '', new_query, ''))
        logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (embed)")
        return result
    # live: only way
    if 'youtube.com' in domain and (path.startswith('/live/') or path.endswith('/live')):
        result = urlunparse((parsed.scheme, domain, path, '', '', ''))
        logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (live)")
        return result
    # fallback for CLEAN_QUERY domains (suffix match)
    for clean_domain in getattr(Config, 'CLEAN_QUERY', []):
        if domain == clean_domain or domain.endswith('.' + clean_domain):
            result = urlunparse((parsed.scheme, domain, parsed.path, '', '', ''))
            logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (clean domain)")
            return result
    # For all other URLs, return them as they are
    result = urlunparse((parsed.scheme, domain, parsed.path, parsed.params, parsed.query, ''))
    logger.info(f"normalize_url_for_cache: '{original_url}' -> '{result}' (fallback)")
    return result


def extract_real_url_if_google(url: str) -> str:
    """
    If the link is a redirect via Google, returns the target link.
    Otherwise, returns the original link.
    """
    parsed = urlparse(url)
    if parsed.netloc.endswith('google.com') and parsed.path.startswith('/url'):
        qs = parse_qs(parsed.query)
        # Google may use either ?q= or ?url=
        real_url = qs.get('q') or qs.get('url')
        if real_url:
            # Take the first variant, decode if needed
            return unquote(real_url[0])
    return url



def get_clean_playlist_url(url: str) -> str:
    """Returns the clean playlist URL for YouTube (https://www.youtube.com/playlist?list=...) or the original URL for other sites."""
    original_url = url
    m = re.search(r'list=([A-Za-z0-9_-]+)', url)
    if m:
        result = f"https://www.youtube.com/playlist?list={m.group(1)}"
        logger.info(f"get_clean_playlist_url: '{original_url}' -> '{result}'")
        return result
    logger.info(f"get_clean_playlist_url: '{original_url}' -> '{original_url}' (no list parameter)")
    return url



def strip_range_from_url(url: str) -> str:
    """Removes a range of the form *1*3 or *1*10000 from the end of the URL."""
    original_url = url
    result = re.sub(r'\*\d+\*\d+$', '', url)
    if original_url != result:
        logger.info(f"strip_range_from_url: '{original_url}' -> '{result}'")
    return result


TWITTER_MIRROR_HOSTS = {
    'vxtwitter.com': 'twitter.com',
    'www.vxtwitter.com': 'www.twitter.com',
    'fixupx.com': 'twitter.com',
    'www.fixupx.com': 'www.twitter.com',
    'fxtwitter.com': 'twitter.com',
    'www.fxtwitter.com': 'www.twitter.com',
    'twittpr.com': 'twitter.com',
    'www.twittpr.com': 'www.twitter.com',
}


def resolve_twitter_mirror_url(url: str) -> str:
    """Map Twitter/X embed-mirror hosts (vxtwitter.com, fixupx.com, fxtwitter.com,
    twittpr.com) to canonical twitter.com hosts without changing the rest of the URL:
    neither gallery-dl nor yt-dlp recognise the mirror hosts.

    api.fxtwitter.com (the JSON API host) is intentionally not included. Hosts are
    matched exactly, so lookalike hosts stay untouched. Any failure returns the URL.
    """
    if not isinstance(url, str) or not url:
        return url
    try:
        parsed = urlparse(url)
        hostname = (parsed.hostname or '').lower()
        replacement = TWITTER_MIRROR_HOSTS.get(hostname)
        if replacement is None:
            return url
        authority = parsed.netloc
        userinfo, separator, hostport = authority.rpartition('@')
        _host, colon, port = hostport.partition(':')
        new_authority = (userinfo + separator if separator else '') + replacement + colon + port
        result = url.replace(authority, new_authority, 1)
        logger.info(f"resolve_twitter_mirror_url: '{url}' -> '{result}'")
        return result
    except ValueError:
        return url


def resolve_facebook_share_url(url: str) -> str:
    """Resolve Facebook /share/v/, /share/r/, /share/<id>/ and fb.watch redirect links
    to the canonical video URL (facebook.com/watch?v=<id>, /<user>/videos/<id>/,
    /reel/<id>), which yt-dlp can extract; the share links themselves are
    'Unsupported URL'.

    Returns the original URL for anything else or when the redirect cannot be
    followed (timeout, network error, JS-only redirect, login wall).
    """
    if not isinstance(url, str) or not url:
        return url
    try:
        parsed = urlparse(url)
        netloc = (parsed.hostname or '').lower()
        is_fb = netloc == 'facebook.com' or netloc.endswith('.facebook.com')
        is_fb_watch = netloc in ('fb.watch', 'www.fb.watch')
        if not ((is_fb and '/share/' in (parsed.path or '')) or is_fb_watch):
            return url

        import requests
        resp = requests.head(
            url,
            allow_redirects=True,
            timeout=6,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'},
        )
        final_url = resp.url
        if not final_url or final_url == url:
            return url

        # Accept only a Facebook URL that is no longer a share link (and not a login wall)
        final_parsed = urlparse(final_url)
        final_host = (final_parsed.hostname or '').lower()
        final_path = final_parsed.path or ''
        if ((final_host == 'facebook.com' or final_host.endswith('.facebook.com'))
                and '/share/' not in final_path and not final_path.startswith('/login')):
            logger.info(f"resolve_facebook_share_url: '{url}' -> '{final_url}'")
            return final_url
        return url
    except Exception as e:
        logger.debug(f"resolve_facebook_share_url: could not resolve '{url}': {e}")
        return url


def resolve_redirect_links_in_text(text: str) -> str:
    """Replace Twitter mirror and Facebook share links in a message text with the
    URLs the downloaders understand (the rest of the text, ranges and tags kept)."""
    if not isinstance(text, str) or not text:
        return text

    def _sub(match):
        link = match.group(0)
        new = resolve_twitter_mirror_url(link)
        if new == link:
            new = resolve_facebook_share_url(link)
        return new

    try:
        return re.sub(r'https?://(?:[\w-]+\.)*(?:vxtwitter|fixupx|fxtwitter|twittpr|facebook)\.com/[^\s\*#]*'
                      r'|https?://(?:www\.)?fb\.watch/[^\s\*#]*', _sub, text)
    except Exception:
        return text
