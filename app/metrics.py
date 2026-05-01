from sqlalchemy import text
from db import engine

def compute_metrics():
    with engine.connect() as conn:

        winrate = conn.execute(text("""
        SELECT COALESCE(
            SUM(CASE WHEN result_r > 0 THEN 1 ELSE 0 END)::float / COUNT(*),
            0
        ) FROM trades
        """)).scalar()

        profit_factor = conn.execute(text("""
        SELECT COALESCE(
            SUM(CASE WHEN profit > 0 THEN profit ELSE 0 END) /
            NULLIF(ABS(SUM(CASE WHEN profit < 0 THEN profit ELSE 0 END)),0),
            0
        ) FROM trades
        """)).scalar()

    return winrate, profit_factor
