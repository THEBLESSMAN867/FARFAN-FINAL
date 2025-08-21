from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel as PydanticBaseModel, Field, ConfigDict


class BaseModel(PydanticBaseModel):
    """Base model with common fields and configuration for all data models."""
    
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        validate_assignment=True,
        use_enum_values=True,
        populate_by_name=True,
        str_strip_whitespace=True
    )
    
    id: UUID = Field(default_factory=uuid4, description="Unique identifier")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(default=None, description="Last update timestamp")
    version: int = Field(default=1, ge=1, description="Version number for optimistic locking")
    
    def dict_for_vector_db(self) -> Dict[str, Any]:
        """Export model data for vector database storage."""
        data = self.model_dump(exclude_none=True)
        # Convert UUID to string for vector DB compatibility
        data["id"] = str(data["id"])
        return data
    
    def update_timestamp(self) -> None:
        """Update the updated_at timestamp."""
        self.updated_at = datetime.utcnow()
        self.version += 1