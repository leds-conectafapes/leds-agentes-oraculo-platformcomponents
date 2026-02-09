import pytest
from datetime import datetime
from oraculo_events.schemas import CloudEvent, InvokeData, ResponseData, EventType
from pydantic import ValidationError

def test_cloudevent_creation():
    event = CloudEvent[InvokeData](
        type=EventType.INVOKE.value,
        source="unit-test",
        data=InvokeData(action="test", params={"k": "v"})
    )
    assert event.id is not None
    assert event.time is not None
    assert event.specversion == "1.0"
    assert event.data.action == "test"

def test_cloudevent_validation_error():
    with pytest.raises(ValidationError):
        CloudEvent(type="missing-source", data={})

def test_invoke_data_structure():
    data = InvokeData(action="act", params={}, context={"u": "1"})
    assert data.action == "act"
    assert data.context == {"u": "1"}

def test_response_data_structure():
    data = ResponseData(task_id="t1", status="ok", data="result")
    assert data.task_id == "t1"
    assert data.status == "ok"
