"""Request schemas."""

from pydantic import BaseModel, ConfigDict, field_validator

from app.validators.message_validator import validate_message


class PostingRequest(BaseModel):
    """Body of POST /posting.

    Only ``message`` is accepted. Any other field (for example ``platform``)
    is rejected because platform selection is handled internally.
    """

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "message": (
                    "Check out our latest business platform and grow "
                    "your online visibility. https://example.com"
                )
            }
        },
    )

    message: str

    @field_validator("message")
    @classmethod
    def check_message(cls, value: str) -> str:
        return validate_message(value)
