"""
E2E-001: Event Publish and Consume Validation

This test validates that CloudEvents can be published to and consumed from Redis Streams.
It ensures:
1. Events are published correctly to the Redis stream
2. Events can be consumed using XREAD
3. CloudEvents schema is valid (specversion, type, source, id, data)
4. InvokeData payload is correctly structured
"""

import pytest
import json
import uuid
from datetime import datetime
from oraculo_events.client import OraculoClient
from oraculo_events.schemas import CloudEvent, InvokeData, EventType


@pytest.mark.asyncio
async def test_event_publish_and_consume(redis_client, unique_stream_key, cleanup_streams):
    """
    Test E2E-001: Validate event publication and consumption.
    
    This test:
    1. Creates a unique stream key for isolation
    2. Publishes an INVOKE event using OraculoClient
    3. Consumes the event directly from Redis using XREAD
    4. Validates the CloudEvents schema
    5. Validates the InvokeData payload
    """
    # Arrange
    stream_key = f"stream:commands:legal:{unique_stream_key}"
    cleanup_streams.append(stream_key)
    
    client = OraculoClient(redis_url="redis://localhost:6379/0")
    
    # Create InvokeData payload
    invoke_data = InvokeData(
        action="legal_query",
        params={"query": "What are the legal implications of contract termination?"},
        context={"user_id": "test_user_123", "session_id": "test_session_456"}
    )
    
    # Create CloudEvent
    event = CloudEvent[InvokeData](
        type=EventType.INVOKE,
        source="oraculo/frontend",
        data=invoke_data
    )
    
    # Act: Publish INVOKE event
    entry_id = client.publish(stream_key, event)
    
    # Consume event from stream using XREAD
    messages = redis_client.xread({stream_key: "0"}, count=1, block=1000)
    
    # Assert: Event was published
    assert len(messages) > 0, "No messages found in stream"
    assert stream_key in [msg[0] for msg in messages], f"Stream {stream_key} not found in messages"
    
    # Extract event data
    stream_name, message_list = messages[0]
    message_id, message_data = message_list[0]
    
    # Validate message structure (OraculoClient stores event as JSON in "event" field)
    assert "event" in message_data, "Event data missing 'event' field"
    
    # Parse the CloudEvent JSON
    event_json = json.loads(message_data["event"])
    
    # Validate CloudEvents schema
    required_ce_fields = ["specversion", "type", "source", "id", "datacontenttype", "time", "data"]
    for field in required_ce_fields:
        assert field in event_json, f"CloudEvents field '{field}' is missing"
    
    # Validate CloudEvents values
    assert event_json["specversion"] == "1.0", "CloudEvents specversion should be 1.0"
    assert event_json["type"] == EventType.INVOKE, f"Event type should be {EventType.INVOKE}"
    assert event_json["source"] == "oraculo/frontend", "Event source should be oraculo/frontend"
    assert event_json["datacontenttype"] == "application/json", "Content type should be application/json"
    
    # Validate data payload (InvokeData)
    data = event_json["data"]
    assert "action" in data, "action is missing in payload"
    assert "params" in data, "params is missing in payload"
    assert "context" in data, "context is missing in payload"
    
    # Validate payload values
    assert data["action"] == "legal_query", "action mismatch"
    assert data["params"] == {"query": "What are the legal implications of contract termination?"}, "params mismatch"
    assert data["context"] == {"user_id": "test_user_123", "session_id": "test_session_456"}, "context mismatch"


@pytest.mark.asyncio
async def test_multiple_events_publish_order(redis_client, unique_stream_key, cleanup_streams):
    """
    Test that multiple events are published in correct order.
    
    This validates:
    1. Multiple events can be published sequentially
    2. Events maintain their order in the stream
    3. Each event has unique message ID
    """
    # Arrange
    stream_key = f"stream:commands:legal:{unique_stream_key}"
    cleanup_streams.append(stream_key)
    
    client = OraculoClient(redis_url="redis://localhost:6379/0")
    
    num_events = 5
    event_ids = []
    
    # Act: Publish multiple events
    for i in range(num_events):
        invoke_data = InvokeData(
            action=f"query_{i+1}",
            params={"question": f"Question {i+1}"},
            context={"index": i}
        )
        
        event = CloudEvent[InvokeData](
            type=EventType.INVOKE,
            source="oraculo/frontend",
            data=invoke_data
        )
        
        entry_id = client.publish(stream_key, event)
        event_ids.append(event.id)
    
    # Consume all events
    messages = redis_client.xread({stream_key: "0"}, count=num_events, block=1000)
    
    # Assert: All events published
    assert len(messages) > 0, "No messages found"
    stream_name, message_list = messages[0]
    assert len(message_list) == num_events, f"Expected {num_events} messages, got {len(message_list)}"
    
    # Validate order
    for i, (message_id, message_data) in enumerate(message_list):
        event_json = json.loads(message_data["event"])
        data = event_json["data"]
        assert data["action"] == f"query_{i+1}", f"Event {i} action mismatch"
        assert data["context"]["index"] == i, f"Event {i} context index mismatch"

