"""
Async MongoDB access layer (Motor driver).

Collections:
  users        -- one document per telegram user, tracks conversion_count
  conversions  -- one document per conversion attempt (success or failed)
"""

import logging
from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorClient

import config

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient = None
_db = None


def init_db():
    """Create the Mongo client/db handles. Safe to call once at startup."""
    global _client, _db
    if _db is not None:
        return _db

    _client = AsyncIOMotorClient(config.MONGO_URI, serverSelectionTimeoutMS=10000)
    _db = _client[config.MONGO_DB_NAME]
    logger.info(f"connected to mongodb database '{config.MONGO_DB_NAME}'")
    return _db


def get_db():
    if _db is None:
        return init_db()
    return _db


async def ping() -> bool:
    """Quick connectivity check, used by the health server / startup log."""
    try:
        await get_db().command("ping")
        return True
    except Exception as e:
        logger.error(f"mongodb ping failed: {e}")
        return False


async def upsert_user(user_id: int, username: str, first_name: str) -> None:
    db = get_db()
    now = datetime.now(timezone.utc)
    await db.users.update_one(
        {"_id": user_id},
        {
            "$set": {
                "username": username or "",
                "first_name": first_name or "",
                "last_active": now,
            },
            "$setOnInsert": {
                "joined_at": now,
                "conversions_count": 0,
            },
        },
        upsert=True,
    )


async def increment_user_conversions(user_id: int) -> None:
    db = get_db()
    await db.users.update_one({"_id": user_id}, {"$inc": {"conversions_count": 1}})


async def log_conversion(
    user_id: int,
    username: str,
    input_file_name: str,
    input_file_size: int,
    output_format: str,
    status: str,
    duration_ms: int = None,
    error_message: str = None,
) -> None:
    db = get_db()
    doc = {
        "user_id": user_id,
        "username": username or "",
        "input_file_name": input_file_name,
        "input_file_size": input_file_size,
        "output_format": output_format,
        "status": status,
        "duration_ms": duration_ms,
        "error_message": error_message,
        "created_at": datetime.now(timezone.utc),
    }
    await db.conversions.insert_one(doc)
    if status == "success":
        await increment_user_conversions(user_id)


async def get_user_stats(user_id: int) -> dict:
    db = get_db()
    return await db.users.find_one({"_id": user_id})


async def get_global_stats() -> dict:
    db = get_db()
    total_users = await db.users.count_documents({})
    total_success = await db.conversions.count_documents({"status": "success"})
    total_failed = await db.conversions.count_documents({"status": "failed"})
    return {
        "total_users": total_users,
        "total_conversions": total_success,
        "total_failed": total_failed,
    }
