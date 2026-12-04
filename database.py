import aiosqlite
from datetime import datetime, timedelta

DB_PATH = "casino.db"
DAILY_COOLDOWN_HOURS = 24

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                balance INTEGER DEFAULT 1000,
                xp INTEGER DEFAULT 0,
                level INTEGER DEFAULT 1,
                pity_count INTEGER DEFAULT 0,
                last_daily TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                item_name TEXT,
                rarity TEXT,
                obtained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

def xp_for_level(level: int) -> int:
    return int(100 * (level ** 1.5))

def level_from_xp(xp: int) -> int:
    lvl = 1
    while xp_for_level(lvl + 1) <= xp:
        lvl += 1
    return lvl

async def get_or_create_user(user_id: int, username: str) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        if not row:
            await db.execute(
                "INSERT INTO users (user_id, username, balance) VALUES (?, ?, 1000)",
                (user_id, username)
            )
            await db.commit()
            return await get_user_profile(user_id)
        return dict(row)

async def get_user_profile(user_id: int) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None

async def update_balance(user_id: int, amount: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (amount, user_id)
        )
        await db.commit()

async def get_balance(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT balance FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return row[0] if row else 0

async def add_xp(user_id: int, amount: int) -> tuple:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT xp, level FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        old_level = row["level"]
        new_xp = row["xp"] + amount
        new_level = level_from_xp(new_xp)
        await db.execute(
            "UPDATE users SET xp = ?, level = ? WHERE user_id = ?",
            (new_xp, new_level, user_id)
        )
        await db.commit()
        return new_level, (new_level > old_level)

async def get_pity(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT pity_count FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return row[0] if row else 0

async def set_pity(user_id: int, value: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET pity_count = ? WHERE user_id = ?",
            (value, user_id)
        )
        await db.commit()

async def can_claim_daily(user_id: int) -> tuple:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT last_daily FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        if not row or row["last_daily"] is None:
            return True, ""
        last = datetime.fromisoformat(row["last_daily"])
        next_time = last + timedelta(hours=DAILY_COOLDOWN_HOURS)
        if datetime.now() >= next_time:
            return True, ""
        remaining = next_time - datetime.now()
        hours = remaining.seconds // 3600
        minutes = (remaining.seconds % 3600) // 60
        return False, f"{hours}ч {minutes}мин"

async def mark_daily_claimed(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET last_daily = ? WHERE user_id = ?",
            (datetime.now().isoformat(), user_id)
        )
        await db.commit()

async def add_to_inventory(user_id: int, item_name: str, rarity: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO inventory (user_id, item_name, rarity) VALUES (?, ?, ?)",
            (user_id, item_name, rarity)
        )
        await db.commit()

async def get_inventory(user_id: int) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT item_name, rarity, obtained_at FROM inventory WHERE user_id = ? ORDER BY obtained_at DESC",
            (user_id,)
        )
        return await cursor.fetchall()

async def get_top_players(limit: int = 10) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT username, balance, level FROM users ORDER BY balance DESC LIMIT ?",
            (limit,)
        )
        return await cursor.fetchall()