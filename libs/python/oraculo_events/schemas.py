import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Generic, Optional, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")

class EventType(str, Enum):
    INVOKE = "com.oraculo.command.invoke"
    RESPONSE = "com.oraculo.event.agent.response"
    ERROR = "com.oraculo.event.agent.error"
    AUDIT = "com.oraculo.event.audit"

class InvokeData(BaseModel):
    action: str = Field(..., description="Name of the action/tool to invoke")
    params: Dict[str, Any] = Field(default_factory=dict, description="Parameters for the action")
    context: Dict[str, Any] = Field(default_factory=dict, description="User context (session_id, user_id, permissions)")

class ResponseData(BaseModel):
    task_id: str = Field(..., description="Correlation ID to the original command")
    status: str = Field(..., description="Status of the execution (success, error)")
    data: Any = Field(..., description="The result payload")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Execution metadata (latency, model used, etc)")

class AuditData(BaseModel):
    actor: str = Field(..., description="Who performed the action")
    action: str = Field(..., description="What action was performed")
    resource: str = Field(..., description="Target resource")
    outcome: str = Field(..., description="Result of the action (allow, deny, success, failure)")

class ErrorData(BaseModel):
    code: str = Field(..., description="Error code")
    message: str = Field(..., description="Human readable error message")
    stack_trace: Optional[str] = Field(None, description="Stack trace for debugging (dev only)")

class CloudEvent(BaseModel, Generic[T]):
    specversion: str = Field("1.0", description="CloudEvents specification version")
    type: str = Field(..., description="Type of event")
    source: str = Field(..., description="Identifies the context in which an event happened")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier for the event")
    time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Timestamp of when the occurrence happened")
    datacontenttype: str = Field("application/json", description="Content type of data value")
    data: T = Field(..., description="The event payload")

    def dict_for_redis(self) -> Dict[str, Any]:
        """Returns a dictionary representation suitable for Redis streams (strings)."""
        return self.model_dump(mode="json")
