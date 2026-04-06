import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

import dotenv
from asyncpg import create_pool, Pool, Connection
from loguru import logger


dotenv.load_dotenv()

DB_URL = os.getenv("DATABASE_URL")
DB_POOL_MIN_SIZE = int(os.getenv("DB_POOL_MIN_SIZE", "1"))
DB_POOL_MAX_SIZE = int(os.getenv("DB_POOL_MAX_SIZE", "10"))

conn_pool: Optional[Pool] = None


async def _create_tables(conn: Connection) -> None:
    """Create database tables if they don't exist."""
    create_document_table = """
    CREATE TABLE IF NOT EXISTS documents (
        id SERIAL PRIMARY KEY,
        policy_number VARCHAR(8) NOT NULL,
        claim_amount NUMERIC NOT NULL CHECK (claim_amount >= 0),
        status VARCHAR(63) NOT NULL
    );
    """

    create_batch_table = """
    CREATE TABLE IF NOT EXISTS batches (
        id SERIAL PRIMARY KEY,
        total_amount NUMERIC NOT NULL CHECK (total_amount >= 0),
        document_ids INT[] NOT NULL,
        timestamp TIMESTAMP NOT NULL DEFAULT NOW()
    );
    """
    
    async with conn.transaction():
        await conn.execute(create_document_table)
        await conn.execute(create_batch_table)
    
    logger.info("Database tables verified")


async def init_postgres() -> None:
    """Initialize PostgreSQL connection pool and create tables."""
    global conn_pool

    if DB_URL is None:
        raise ValueError("DATABASE_URL environment variable is not set")

    try:
        logger.info(f"Creating PostgreSQL connection pool (min={DB_POOL_MIN_SIZE}, max={DB_POOL_MAX_SIZE})")
        conn_pool = await create_pool(
            dsn=DB_URL, 
            min_size=DB_POOL_MIN_SIZE, 
            max_size=DB_POOL_MAX_SIZE
        )
        logger.info("PostgreSQL connection pool created successfully")
    except Exception as e:
        logger.error(f"Error initializing PostgreSQL connection pool: {e}")
        raise

    try:
        async with conn_pool.acquire() as conn:
            await _create_tables(conn)
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        await close_postgres()
        raise


async def get_postgres() -> Pool:
    """Get the PostgreSQL connection pool."""
    global conn_pool

    if conn_pool is None:
        raise RuntimeError("PostgreSQL connection pool is not initialized. Call init_postgres() first.")

    return conn_pool


@asynccontextmanager
async def get_db_connection() -> AsyncGenerator[Connection, None]:
    """Context manager for acquiring a database connection from the pool."""
    pool = await get_postgres()
    async with pool.acquire() as conn:
        yield conn


async def close_postgres() -> None:
    """Close the PostgreSQL connection pool."""
    global conn_pool

    if conn_pool is not None:
        try:
            logger.info("Closing PostgreSQL connection pool...")
            await conn_pool.close()
            conn_pool = None
            logger.info("PostgreSQL connection pool closed successfully")
        except Exception as e:
            logger.error(f"Error closing PostgreSQL connection pool: {e}")
            raise
    else:
        logger.warning("PostgreSQL connection pool was not initialized")
