from pydantic import BaseModel


class StatsResponse(BaseModel):
    total_documents_processed: int
    total_claimed_amount: float
    total_batches_created: int
    average_batch_size: float
