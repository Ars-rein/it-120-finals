"""Opens the PostgreSQL connection pool."""
from psycopg_pool import ConnectionPool


def open_pool(settings):
    pool = ConnectionPool(kwargs=settings, min_size=1, max_size=8, timeout=10,
                          check=ConnectionPool.check_connection, open=True)
    pool.wait(timeout=30)
    return pool
