"""
Failover between a local machine (primary) and a host such as Render (standby).

Only one instance may be connected to Telegram at a time, otherwise every link would be handled
twice. Instances agree through a lease document in MongoDB (DATABASE_URL):

- BOT_ROLE=primary (the local machine): takes the lease whenever it is up. While it runs it also
  writes a "primary alive" heartbeat.
- BOT_ROLE=standby (the host): takes the lease only when the primary has not been seen for
  LEADER_TTL seconds; as soon as the primary is back, the standby stops its bot and hands over.
- No BOT_ROLE (or no DATABASE_URL): failover is off and the bot simply runs.

Timings: heartbeat every LEADER_BEAT (15 s), lease/heartbeat valid for LEADER_TTL (45 s).
So a failover takes about 45-60 s, a handback about 15-30 s. Links sent in that gap can be
picked up with /catchup.
"""

import os
import socket
import time

from HELPERS import state_store

try:
    from HELPERS.logger import logger
except Exception:  # pragma: no cover - logger needs the full bot environment
    import logging
    logger = logging.getLogger("leader")


def role():
    value = (os.environ.get("BOT_ROLE") or "").strip().lower()
    return value if value in ("primary", "standby") else None


def enabled() -> bool:
    return role() is not None and state_store.enabled()


INSTANCE = os.environ.get("INSTANCE_NAME") or f"{socket.gethostname()}-{os.getpid()}"


def _ttl():
    return float(os.environ.get("LEADER_TTL", "45") or 45)


def _beat():
    return float(os.environ.get("LEADER_BEAT", "15") or 15)


def _col():
    return state_store._db()["leader"]


def _primary_alive(now):
    doc = _col().find_one({"_id": "primary_alive"})
    return bool(doc and doc.get("instance") != INSTANCE and now - float(doc.get("at", 0)) < _ttl())


def _heartbeat_primary(now):
    _col().update_one({"_id": "primary_alive"}, {"$set": {"at": now, "instance": INSTANCE}}, upsert=True)


def try_acquire() -> bool:
    """One attempt to become (or stay) the leader."""
    now = time.time()
    try:
        if role() == "primary":
            _heartbeat_primary(now)
        elif _primary_alive(now):
            return False  # the primary is up: a standby never takes over
        col = _col()
        lease = {"holder": INSTANCE, "role": role(), "expires": now + _ttl(), "at": now}
        doc = col.find_one({"_id": "lease"})
        if doc is None:
            try:
                col.insert_one({"_id": "lease", **lease})
                return True
            except Exception:
                return False  # someone else inserted it first
        if doc.get("holder") == INSTANCE or float(doc.get("expires", 0)) < now:
            result = col.update_one({"_id": "lease", "holder": doc.get("holder"), "expires": doc.get("expires")},
                                    {"$set": lease})
            return result.modified_count == 1
        return False
    except Exception as e:
        logger.warning(f"[LEADER] lease check failed: {e}")
        return False


def release():
    try:
        _col().update_one({"_id": "lease", "holder": INSTANCE}, {"$set": {"holder": None, "expires": 0}})
    except Exception as e:
        logger.warning(f"[LEADER] release failed: {e}")


def wait_until_leader(sleep=time.sleep):
    """Block until this instance holds the lease (returns at once when failover is off)."""
    if not enabled():
        return
    logger.info(f"[LEADER] {INSTANCE} ({role()}) waiting for leadership")
    while not try_acquire():
        sleep(_beat())
    logger.info(f"[LEADER] {INSTANCE} ({role()}) is the leader now")


def wait_until_lost(sleep=time.sleep):
    """While leading, keep the lease; return when it is lost or a standby must hand back."""
    if not enabled():
        return
    while True:
        sleep(_beat())
        now = time.time()
        try:
            if role() == "standby" and _primary_alive(now):
                logger.info("[LEADER] primary is back, handing over")
                return
        except Exception as e:
            logger.warning(f"[LEADER] primary check failed: {e}")
        if not try_acquire():
            logger.warning("[LEADER] lease lost")
            return
