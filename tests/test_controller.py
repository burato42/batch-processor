import pytest
import pytest_asyncio
import os
import asyncpg
from src.service.controller import create_document, process_batch
from src.models.document import DocumentCreation

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://myuser:password@localhost:5432/mydb")


@pytest_asyncio.fixture(loop_scope="function")
async def conn():
    connection = await asyncpg.connect(TEST_DATABASE_URL)
    transaction = connection.transaction()
    await transaction.start()
    yield connection
    await transaction.rollback()
    await connection.close()


@pytest.mark.asyncio
async def test_batch_processing_success(conn):
    doc1 = await create_document(DocumentCreation(policy_number="AB123456", claim_amount=100.0), conn)
    doc2 = await create_document(DocumentCreation(policy_number="CD654321", claim_amount=200.0), conn)
    assert doc1.status == "pending"
    assert doc2.status == "pending"

    batch = await process_batch([doc1.id, doc2.id], conn)
    assert batch is not None
    assert batch.total_amount == 300.0
    assert set(batch.document_ids) == {doc1.id, doc2.id}

    result = await conn.fetch("SELECT status FROM documents WHERE id = ANY($1)", [doc1.id, doc2.id])
    assert all(r["status"] == "completed" for r in result)


@pytest.mark.asyncio
async def test_batch_processing_success(conn):
    # Create two pending documents
    doc1 = await create_document(DocumentCreation(policy_number="AB123456", claim_amount=100.0), conn)
    doc2 = await create_document(DocumentCreation(policy_number="CD654321", claim_amount=200.0), conn)
    assert doc1.status == "pending"
    assert doc2.status == "pending"

    # Process batch
    batch = await process_batch([doc1.id, doc2.id], conn)
    assert batch is not None
    assert batch.total_amount == 300.0
    assert set(batch.document_ids) == {doc1.id, doc2.id}

    # Check documents are completed
    result = await conn.fetch("SELECT status FROM documents WHERE id = ANY($1)", [doc1.id, doc2.id])
    assert all(r['status'] == 'completed' for r in result)


@pytest.mark.asyncio
async def test_rollback_on_nonexisting_document(conn):
    # Create one pending document
    doc1 = await create_document(DocumentCreation(policy_number="AB123456", claim_amount=100.0), conn)
    assert doc1.status == "pending"

    # Try to process batch with non-existing document id
    with pytest.raises(ValueError):
        await process_batch([doc1.id, 999], conn)

    # Check document is still pending
    result = await conn.fetchrow("SELECT status FROM documents WHERE id = $1", doc1.id)
    assert result['status'] == 'pending'

    # No batch created
    count = await conn.fetchval("SELECT COUNT(*) FROM batches")
    assert count == 0


@pytest.mark.asyncio
async def test_rollback_on_nonpending_document(conn):
    # Create one pending document
    doc1 = await create_document(DocumentCreation(policy_number="AB123456", claim_amount=100.0), conn)
    assert doc1.status == "pending"

    # Process batch first time
    batch1 = await process_batch([doc1.id], conn)
    assert batch1 is not None
    assert batch1.total_amount == 100.0

    # Check document is completed
    result = await conn.fetchrow("SELECT status FROM documents WHERE id = $1", doc1.id)
    assert result['status'] == 'completed'

    # Try to process batch again with the same document
    with pytest.raises(ValueError):
        await process_batch([doc1.id], conn)

    # Check document is still completed
    result = await conn.fetchrow("SELECT status FROM documents WHERE id = $1", doc1.id)
    assert result['status'] == 'completed'

    # Only one batch created
    count = await conn.fetchval("SELECT COUNT(*) FROM batches")
    assert count == 1
