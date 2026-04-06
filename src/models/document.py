from typing import Annotated, Literal

from pydantic import BaseModel, Field


class DocumentCreation(BaseModel):
    policy_number: str = Field(
        pattern=r"^[A-Z]{2}\d{6}$",
        description="Policy number with format: AB123456 (2 letters followed by 6 digits)",
    )
    claim_amount: float = Field(gt=0, description="Claimed amount")
    status: Annotated[
        str, Literal["pending"], Field(description="The status must be 'pending'")
    ]


class DocumentResponse(DocumentCreation):
    id: int
    status: Annotated[
        str,
        Literal["pending", "processing", "completed"],
        Field(description="Document processing status"),
    ]
