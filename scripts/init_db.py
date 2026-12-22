"""Create all tables and load the seed data.

Usage (from the project root):
    python scripts/init_db.py

Drops the 12 project tables if they exist, then runs every file in
sql/schema/ and sql/seed/ in file-name order (foreign-key order).
"""
import os
import sys
from pathlib import Path

import psycopg

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent.parent
TABLES = ["Conversation_Archives","Partner_Matches", "Reports", "Reviews", "Session_Notes", "Messages",
          "Sessions", "Availabilities", "User_Languages", "Languages", "Users", "Roles"]


def run_folder(conn, folder):
    for path in sorted((ROOT / "sql" / folder).glob("*.sql")):
        print(f"  running {path.relative_to(ROOT)}")
        conn.execute(path.read_text(encoding="utf-8"))


def main():
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL is not set (copy .env.example to .env).")
    with psycopg.connect(url) as conn:
        print("Dropping old tables...")
        conn.execute("DROP TABLE IF EXISTS " + ", ".join(TABLES) + " CASCADE")
        print("Creating tables...")
        run_folder(conn, "schema")
        print("Loading seed data...")
        run_folder(conn, "seed")
    print("Done.")


if __name__ == "__main__":
    main()
