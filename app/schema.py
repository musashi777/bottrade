from sqlalchemy import MetaData, Table, Column, String, Float

metadata = MetaData()

trades = Table(
    "trades",
    metadata,
    Column("trade_id", String, primary_key=True),
    Column("date", String),
    Column("asset", String),
    Column("session", String),
    Column("direction", String),
    Column("score", Float),
    Column("rr", Float),
    Column("result_r", Float),
    Column("profit", Float),
)
