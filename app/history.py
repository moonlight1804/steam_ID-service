import sqlite3
from contextlib import closing
#история
def save_stats(profile):
    games = profile.games
    if games.is_private:
        return None
    with closing(sqlite3.connect("history.db")) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY,
                steam_id TEXT NOT NULL,
                checked_at TEXT DEFAULT CURRENT_TIMESTAMP,
                games INTEGER,
                minutes INTEGER,
                usd REAL
            )
        """)
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("""
            SELECT games, minutes, usd FROM history
            WHERE steam_id = ? ORDER BY id DESC LIMIT 1
        """, (profile.steam_id,)).fetchone()
        db.execute("""
            INSERT INTO history (steam_id, games, minutes, usd)
            VALUES (?, ?, ?, ?)
        """, (profile.steam_id, games.games_count, games.total_playtime_minutes, games.total_value_usd))
    if previous is None:
        return None
    count, minutes, usd = previous
    price_change = None
    if usd is not None and games.total_value_usd is not None:
        price_change = round(games.total_value_usd - usd, 2)
    return {
        "games": games.games_count - count,
        "minutes": games.total_playtime_minutes - minutes,
        "usd": price_change
    }
