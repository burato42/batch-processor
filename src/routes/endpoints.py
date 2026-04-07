from typing import Optional

from asyncpg.pool import PoolConnectionProxy
from fastapi import APIRouter, HTTPException, Depends
from loguru import logger
from pydantic import ValidationError

from src.database.postgres import get_connection
from src.models.batch import BatchResponse, BatchCreation
from src.models.document import DocumentResponse, DocumentCreation
from src.models.stats import StatsResponse
from src.service.controller import (
    create_document,
    process_batch,
    retrieve_batch,
    retrieve_batch_documents,
    get_stats,
)

router = APIRouter()


@router.post("/documents", response_model=DocumentResponse)
async def create_document_endpoint(
    document: DocumentCreation,
    conn: PoolConnectionProxy = Depends(get_connection),
) -> DocumentResponse:
    try:
        created_document = await create_document(document, conn)
        if created_document is None:
            raise HTTPException(status_code=500, detail="Failed to create document")
        return created_document
    except ValidationError as ve:
        logger.error("Validation error: {}", ve)
        raise HTTPException(
            status_code=422, detail="Validation Error, check your input data"
        )
    except Exception as e:
        logger.error("Error creating document: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.post("/batches/process", response_model=BatchResponse)
async def process_batch_endpoint(
    batch: BatchCreation,
    conn: PoolConnectionProxy = Depends(get_connection),
) -> BatchResponse:
    try:
        batch_response = await process_batch(batch.document_ids, conn)
        if batch_response is None:
            raise HTTPException(
                status_code=422,
                detail="Cannot process batch. Ensure all documents are pending and exist.",
            )
        return batch_response
    except HTTPException:
        raise
    except ValueError as ve:
        logger.error("Value error: {}", ve)
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception as e:
        logger.error("Error processing batch: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/batches/{batch_id}", response_model=BatchResponse)
async def retrieve_batch_endpoint(
    batch_id: int, conn: PoolConnectionProxy = Depends(get_connection)
) -> BatchResponse:
    try:
        batch_response = await retrieve_batch(batch_id, conn)
        if batch_response is None:
            raise HTTPException(status_code=404, detail="Batch not found")
        return batch_response
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error retrieving batch: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/batches/{batch_id}/documents", response_model=list[DocumentResponse])
async def retrieve_batch_documents_endpoint(
    batch_id: int,
    conn: PoolConnectionProxy = Depends(get_connection),
) -> list[DocumentResponse]:
    try:
        documents = await retrieve_batch_documents(batch_id, conn)
        return documents
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.error("Error retrieving batch documents: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/stats", response_model=StatsResponse)
async def get_stats_endpoint(
    conn: PoolConnectionProxy = Depends(get_connection),
) -> Optional[StatsResponse]:
    try:
        stats_response = await get_stats(conn)
        return stats_response
    except Exception as e:
        logger.error("Error retrieving stats: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")
