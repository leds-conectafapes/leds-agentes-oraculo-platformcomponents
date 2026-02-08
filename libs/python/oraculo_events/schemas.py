from datetime import datetime
from typing import Dict, List, Optional, Any, Literal
from pydantic import BaseModel, Field, UUID4
import uuid

# --- Base Models ---

class OraculoBaseEvent(BaseModel):
    """Base CloudEvent structure for Oraculo platform."""
    specversion: str = "1.0"
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: str
    type: str
    time: datetime = Field(default_factory=datetime.utcnow)
    datacontenttype: str = "application/json"
    data: Dict[str, Any]

# --- Data Payloads ---

class UserContext(BaseModel):
    user_id: str
    roles: List[str] = []

class BaseData(BaseModel):
    task_id: Optional[str] = None

class InvokeCommandData(BaseData):
    agent_target: str
    action: str
    params: Dict[str, Any] = {}
    user_context: UserContext

class AgentResponseMetadata(BaseModel):
    model: Optional[str] = None
    latency_ms: Optional[int] = None
    tokens_input: Optional[int] = None
    tokens_output: Optional[int] = None

class AgentResponseData(BaseData):
    status: Literal["success", "partial", "error"]
    data: Dict[str, Any]
    metadata: AgentResponseMetadata = Field(default_factory=AgentResponseMetadata)

class ErrorData(BaseData):
    error_code: str
    message: str
    stack_trace: Optional[str] = None

class AuditLogData(BaseModel):
    actor: str
    action: str
    resource: str
    outcome: str
    details: Optional[str] = None

# --- Specific Events ---

class InvokeEvent(OraculoBaseEvent):
    type: Literal["com.oraculo.command.invoke"] = "com.oraculo.command.invoke"
    data: InvokeCommandData

class AgentResponseEvent(OraculoBaseEvent):
    type: Literal["com.oraculo.event.agent.response"] = "com.oraculo.event.agent.response"
    data: AgentResponseData

class AgentErrorEvent(OraculoBaseEvent):
    type: Literal["com.oraculo.event.agent.error"] = "com.oraculo.event.agent.error"
    data: ErrorData

class AuditEvent(OraculoBaseEvent):
    type: Literal["com.oraculo.event.audit"] = "com.oraculo.event.audit"
    data: AuditLogData
