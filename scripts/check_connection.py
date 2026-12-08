from sqlalchemy import text
from shared.db import engine

if __name__ == "__main__":
    with engine.connect() as conn:
        print(conn.execute(text("SELECT version()")).scalar())
