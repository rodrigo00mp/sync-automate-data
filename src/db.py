import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
MYSQL_URI = os.getenv("MYSQL_URI")
engine = create_engine(MYSQL_URI, pool_pre_ping=True, future=True)

# quick test function


def ping():
    with engine.connect() as conn:
        return conn.execute(text("SELECT 1")).scalar()
