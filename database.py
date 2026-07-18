import aiosqlite

async def init_db():
    async with aiosqlite.connect("bot_data.db") as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS purchases (
                user_id INTEGER PRIMARY KEY,
                address TEXT,
                amount_litoshis INTEGER,
                role_assigned INTEGER DEFAULT 0
            )
        """)
        await db.commit()

async def add_pending_purchase(user_id, address, amount_litoshis):
    async with aiosqlite.connect("bot_data.db") as db:
        await db.execute(
            "INSERT OR REPLACE INTO purchases (user_id, address, amount_litoshis) VALUES (?, ?, ?)",
            (user_id, address, amount_litoshis)
        )
        await db.commit()

async def get_pending_purchases():
    async with aiosqlite.connect("bot_data.db") as db:
        async with db.execute("SELECT user_id, address, amount_litoshis FROM purchases WHERE role_assigned = 0") as cursor:
            return await cursor.fetchall()

async def mark_as_completed(user_id):
    async with aiosqlite.connect("bot_data.db") as db:
        await db.execute("UPDATE purchases SET role_assigned = 1 WHERE user_id = ?", (user_id,))
        await db.commit()
