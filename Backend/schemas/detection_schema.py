from pydantic import BaseModel, Field


class DetectionRequest(BaseModel):

    engagement_name: str = Field(
        min_length=1,
        description="A single engagement_name value to classify"
    )


class DetectionResponse(BaseModel):

    classification: str
    keyword: str | None = None
    matched_text: str | None = None
    method: str | None = None
    score: float = 0.0
    reason: str = ""
