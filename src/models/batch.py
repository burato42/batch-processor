import datetime

from pydantic import BaseModel


class BatchCreation(BaseModel):
    document_ids: list[int]


class BatchResponse(BatchCreation):
    id: int
    total_amount: float
    timestamp: datetime.datetime  # unix timestamp
