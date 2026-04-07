from typing import Optional

from asyncpg.pool import PoolConnectionProxy
from loguru import logger

from src.models.batch import BatchResponse
from src.models.document import DocumentCreation, DocumentResponse
from src.models.stats import StatsResponse


async def create_document(
    document: DocumentCreation, conn: PoolConnectionProxy
) -> Optional[DocumentResponse]:
    query = """
        INSERT INTO documents (policy_number, claim_amount, status)
        VALUES ($1, $2, $3)
        RETURNING id, policy_number, claim_amount, status
        """
    async with conn.transaction():
        result = await conn.fetchrow(
            query, document.policy_number, document.claim_amount, document.status
        )

        if result:
            return DocumentResponse(
                id=result["id"],
                policy_number=result["policy_number"],
                claim_amount=result["claim_amount"],
                status=result["status"],
            )
        else:
            logger.error("Failed to create document: {}", document)
            return None


async def process_batch(
    document_ids: list[int], conn: PoolConnectionProxy
) -> Optional[BatchResponse]:
    async with conn.transaction():
        records = await conn.fetch(
            """
            SELECT * FROM documents
            WHERE id = ANY($1) AND status = 'pending'
            ORDER BY id
            FOR UPDATE
        """,
            document_ids,
        )

        logger.debug("Fetched records for document ids {}: {}", document_ids, records)
        if not records:
            raise ValueError(f"No pending documents found for ids: {document_ids}")

        found_ids = {record["id"] for record in records}
        if set(document_ids) != found_ids:
            raise ValueError(f"""
            Some of the documnents are not found or not pending. 
            Requested: {document_ids}, Found: {found_ids}""")

        # Do we really need this stage?
        await conn.execute(
            """
            UPDATE documents
            SET status = 'processing'
            WHERE id = ANY($1)
            """,
            document_ids,
        )

        processed_batch = await conn.fetchrow(
            """
            INSERT INTO batches (total_amount, document_ids)
            VALUES ($1, $2)
            RETURNING id, total_amount, document_ids, timestamp
            """,
            sum(
                record["claim_amount"] for record in records
            ),  # We can do this in the DB, but it's fine for our purposes
            document_ids,
        )

        if not processed_batch:
            logger.error("Failed to create batch for document ids: {}", document_ids)
            return None

        await conn.execute(
            """
            UPDATE documents
            SET status = 'completed'
            WHERE id = ANY($1)
            """,
            document_ids,
        )
    return BatchResponse(
        id=processed_batch["id"],
        total_amount=processed_batch["total_amount"],
        document_ids=processed_batch["document_ids"],
        timestamp=processed_batch["timestamp"],
    )


async def retrieve_batch(
    batch_id: int, conn: PoolConnectionProxy
) -> Optional[BatchResponse]:
    query = """
        SELECT id, total_amount, document_ids, timestamp
        FROM batches
        WHERE id = $1
    """
    result = await conn.fetchrow(query, batch_id)

    if result:
        return BatchResponse(
            id=result["id"],
            total_amount=result["total_amount"],
            document_ids=result["document_ids"],
            timestamp=result["timestamp"],
        )
    else:
        logger.error("Batch with id {} not found", batch_id)
        return None


async def retrieve_batch_documents(
    batch_id: int, conn: PoolConnectionProxy
) -> list[DocumentResponse]:
    query = """
        SELECT d.id, d.policy_number, d.claim_amount, d.status
        FROM documents d
        JOIN batches b ON d.id = ANY(b.document_ids)
        WHERE b.id = $1
    """
    results = await conn.fetch(query, batch_id)
    if not results:
        logger.error("No documents found for batch id {}", batch_id)
        raise ValueError(f"Batch with id {batch_id} not found or has no documents")

    return [
        DocumentResponse(
            id=result["id"],
            policy_number=result["policy_number"],
            claim_amount=result["claim_amount"],
            status=result["status"],
        )
        for result in results
    ]


async def get_stats(conn: PoolConnectionProxy) -> Optional[StatsResponse]:
    query = """
        SELECT 
            (SELECT COUNT(*) FROM documents WHERE status = 'completed') AS total_documents_processed,
            (SELECT COALESCE(SUM(claim_amount), 0) FROM documents WHERE status = 'completed') AS total_claimed_amount,
            (SELECT COUNT(*) FROM batches) AS total_batches_created,
            (SELECT COALESCE(AVG(array_length(document_ids, 1)), 0) FROM batches) AS average_batch_size
    """
    result = await conn.fetchrow(query)

    if not result:
        logger.error("Failed to retrieve stats")
        return None

    return StatsResponse(
        total_documents_processed=result["total_documents_processed"],
        total_claimed_amount=float(result["total_claimed_amount"]),
        total_batches_created=result["total_batches_created"],
        average_batch_size=float(result["average_batch_size"]),
    )
