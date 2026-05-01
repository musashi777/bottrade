import pandas as pd
import hashlib
from sqlalchemy.dialects.postgresql import insert
from db import engine
from schema import trades, metadata

def generate_id(row):
    raw = f"{row['date']}_{row['asset']}_{row['direction']}_{row['profit']}_{row.name}"
    return hashlib.sha256(raw.encode()).hexdigest()

def ingest_csv(path: str):
    # Create tables if they don't exist
    metadata.create_all(engine)

    df = pd.read_csv(path)

    # génération ID robuste
    df["trade_id"] = df.apply(generate_id, axis=1)

    records = df.to_dict(orient="records")

    stmt = insert(trades).values(records)
    stmt = stmt.on_conflict_do_nothing(index_elements=["trade_id"])

    with engine.begin() as conn:
        conn.execute(stmt)

if __name__ == "__main__":
    ingest_csv("data/raw/trades.csv")
