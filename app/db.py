import os
from sqlalchemy import create_engine

DB_URL = os.getenv("DATABASE_URL")

engine = create_engine(DB_URL, future=True, pool_pre_ping=True)
