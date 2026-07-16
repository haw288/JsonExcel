from contextlib import contextmanager
from contextvars import ContextVar
from db.connection import get_connection

_db_conn = ContextVar("db_conn", default=None)

@contextmanager
def transaction(config):
    """
    Context manager for database transactions.
    Reuses a single connection for all operations inside the block.
    """
    conn = get_connection(config)
    token = _db_conn.set(conn)
    try:
        with conn: # psycopg2 manages commit/rollback here #test
            yield conn
    finally:
        _db_conn.reset(token)
        conn.close()

def execute_query(config, query, params=None, fetch=False, fetch_one=False):
    """
    Generic query executor.
    """
    conn = _db_conn.get()
    is_managed = conn is not None

    try:
        if not is_managed:
            conn = get_connection(config)

        with conn.cursor() as cur:
            cur.execute(query, params)
            
            if not is_managed:
                conn.commit()

            if fetch_one:
                return cur.fetchone()

            if fetch:
                return cur.fetchall()

    except Exception as e:
        print(f"[DB ERROR] {e}")
        if not is_managed and conn:
            conn.rollback()
        raise
    finally:
        if not is_managed and conn:
            conn.close()