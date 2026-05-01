from sqlalchemy import text
from app.db import engine

def compute_metrics():
    with engine.connect() as conn:
        # Winrate
        winrate = conn.execute(text("""
        SELECT COALESCE(
            SUM(CASE WHEN profit > 0 THEN 1 ELSE 0 END)::float / NULLIF(COUNT(*), 0),
            0
        ) FROM trades
        """)).scalar()

        # Profit Factor
        profit_factor = conn.execute(text("""
        SELECT COALESCE(
            SUM(CASE WHEN profit > 0 THEN profit ELSE 0 END) /
            NULLIF(ABS(SUM(CASE WHEN profit < 0 THEN profit ELSE 0 END)), 0),
            0
        ) FROM trades
        """)).scalar()

        # Espérance (Expectancy)
        # E = (Win Rate * Avg Win) - (Loss Rate * Avg Loss)
        stats = conn.execute(text("""
        SELECT 
            AVG(CASE WHEN profit > 0 THEN profit END) as avg_win,
            AVG(CASE WHEN profit < 0 THEN ABS(profit) END) as avg_loss
        FROM trades
        """)).mappings().first()
        
        avg_win = stats['avg_win'] or 0
        avg_loss = stats['avg_loss'] or 0
        expectancy = (winrate * avg_win) - ((1 - winrate) * avg_loss)

    return winrate, profit_factor, expectancy
