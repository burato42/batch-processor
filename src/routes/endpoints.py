from asyncpg import Pool
from fastapi import APIRouter, HTTPException, Depends
from loguru import logger
from pydantic import ValidationError

from src.database.postgres import get_postgres
from src.models.batch import BatchResponse
from src.models.document import DocumentResponse, DocumentCreation
from src.models.stats import StatsResponse

router = APIRouter()


@router.post("/documents", response_model=DocumentResponse)
async def create_document(
    document: DocumentCreation,
    db_pool: Pool = Depends(get_postgres),
) -> DocumentResponse:
    try:
        created_document = await create_document(document, db_pool)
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
async def process_batch(
    document_ids: list[int],
    db_pool: Pool = Depends(get_postgres),
) -> BatchResponse:
    try:
        batch_response = await process_batch(document_ids, db_pool)
        if batch_response is None:
            raise HTTPException(status_code=500, detail="Failed to process batch")
        return batch_response
    except Exception as e:
        logger.error("Error processing batch: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/batches/{batch_id}", response_model=BatchResponse)
async def retrieve_batch(
    batch_id: int, db_pool: Pool = Depends(get_postgres)
) -> BatchResponse:
    try:
        batch_response = await retrieve_batch(batch_id, db_pool)
        if batch_response is None:
            raise HTTPException(status_code=404, detail="Batch not found")
        return batch_response
    except Exception as e:
        logger.error("Error retrieving batch: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/batches/{batch_id}/documents", response_model=list[DocumentResponse])
async def retrieve_batch_documents(
    batch_id: int,
    db_pool: Pool = Depends(get_postgres),
) -> list[DocumentResponse]:
    try:
        documents = await retrieve_batch_documents(batch_id, db_pool)
        return documents
    except Exception as e:
        logger.error("Error retrieving batch documents: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/stats", response_model=StatsResponse)
async def get_stats(db_pool: Pool = Depends(get_postgres)) -> StatsResponse:
    try:
        stats_response = await get_stats(db_pool)
        if stats_response is None:
            raise HTTPException(status_code=500, detail="Failed to retrieve stats")
        return stats_response
    except Exception as e:
        logger.error("Error retrieving stats: {}", e)
        raise HTTPException(status_code=500, detail="Internal Server Error")
