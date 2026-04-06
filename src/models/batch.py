from pydantic import BaseModel


class BatchCreation(BaseModel):
    document_ids: list[int] = []


class BatchResponse(BatchCreation):
    id: int
    total_amount: float
    timestamp: int  # unix timestamp
