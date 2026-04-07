import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Any, Optional

import dotenv
from asyncpg import create_pool, Pool
from asyncpg.pool import PoolConnectionProxy
from fastapi import FastAPI
from loguru import logger


dotenv.load_dotenv()


class DatabaseManager:
    def __init__(
        self,
        db_url: Optional[str] = None,
        min_size: Optional[int] = None,
        max_size: Optional[int] = None,
    ):
        self.db_url = db_url or os.getenv("DATABASE_URL")
        self.min_size = min_size or int(os.getenv("DB_POOL_MIN_SIZE", "1"))
        self.max_size = max_size or int(os.getenv("DB_POOL_MAX_SIZE", "10"))
        self.pool: Optional[Pool] = None

    async def connect(self) -> None:
        """Initialize PostgreSQL connection pool and create tables."""
        if self.db_url is None:
            raise ValueError("DATABASE_URL environment variable is not set")

        try:
            logger.info(
                f"Creating PostgreSQL connection pool (min={self.min_size}, max={self.max_size})"
            )
            self.pool = await create_pool(
                dsn=self.db_url,
                min_size=self.min_size,
                max_size=self.max_size,
            )
            logger.info("PostgreSQL connection pool created successfully")
        except Exception as e:
            logger.error(f"Error initializing PostgreSQL connection pool: {e}")
            raise

        try:
            async with self.pool.acquire() as conn:
                await self._create_tables(conn)
        except Exception as e:
            logger.error(f"Error creating database tables: {e}")
            await self.disconnect()
            raise

    async def disconnect(self) -> None:
        """Close the PostgreSQL connection pool."""
        if self.pool is not None:
            try:
                logger.info("Closing PostgreSQL connection pool...")
                await self.pool.close()
                logger.info("PostgreSQL connection pool closed successfully")
            except Exception as e:
                logger.error(f"Error closing PostgreSQL connection pool: {e}")
                raise
        else:
            logger.warning("PostgreSQL connection pool was not initialized")

    def is_connected(self) -> bool:
        """Check if the connection pool is initialized."""
        return self.pool is not None

    async def get_pool(self) -> Pool:
        """Get the PostgreSQL connection pool."""
        if self.pool is None:
            raise RuntimeError(
                "PostgreSQL connection pool is not initialized. Call connect() first."
            )
        return self.pool

    @asynccontextmanager
    async def acquire(self) -> AsyncGenerator[Any, None]:
        """Context manager for acquiring a database connection from the pool."""
        pool = await self.get_pool()
        async with pool.acquire() as conn:
            yield conn

    @staticmethod
    async def _create_tables(conn: PoolConnectionProxy) -> None:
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
            timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """

        async with conn.transaction():
            await conn.execute(create_document_table)
            await conn.execute(create_batch_table)

        logger.info("Database tables verified")


db_manager = DatabaseManager()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    await db_manager.connect()
    yield
    await db_manager.disconnect()


async def get_connection() -> AsyncGenerator[Any, Any]:
    """Dependency function to get the PostgreSQL connection pool."""

    if not db_manager.is_connected():
        await db_manager.connect()

    async with db_manager.acquire() as conn:
        yield conn
