from typing import Literal

from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    policy_number: str = Field(
        pattern=r"^[A-Z]{2}\d{6}$",
        description="Policy number with format: AB123456 (2 letters followed by 6 digits)",
    )
    claim_amount: float = Field(gt=0, description="Claimed amount")


class DocumentCreation(DocumentBase):
    status: Literal["pending"] = Field(
        default="pending",
        description="The status must be 'pending'",
    )


class DocumentResponse(DocumentBase):
    id: int
    status: Literal["pending", "processing", "completed"] = Field(
        description="The status must be 'pending', 'processing', or 'completed'"
    )
