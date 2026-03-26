from __future__ import annotations

import os
from contextlib import contextmanager

import psycopg2
from dotenv import load_dotenv

from src.utils.logger import get_logger


load_dotenv()
logger = get_logger(__name__)


def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST"),
        port=os.getenv("POSTGRES_PORT"),
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


@contextmanager
def get_cursor():
    conn = None
    cur = None

    try:
        conn = get_connection()
        cur = conn.cursor()
        yield cur
        conn.commit()

    except Exception as exc:
        if conn is not None:
            conn.rollback()
        logger.error("Database operation failed: %s", exc)
        raise

    finally:
        if cur is not None:
            cur.close()
        if conn is not None:
            conn.close()


print("HOST:", os.getenv("POSTGRES_HOST"))
print("PORT:", os.getenv("POSTGRES_PORT"))
print("DB:", os.getenv("POSTGRES_DB"))
print("USER:", os.getenv("POSTGRES_USER"))
print("PASSWORD:", os.getenv("POSTGRES_PASSWORD"))
