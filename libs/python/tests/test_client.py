import os
import pytest
import time
import uuid
import threading
from oraculo_events.client import EventClient
from oraculo_events.schemas import InvokeEvent, InvokeCommandData, UserContext

REDIS_URL = os.getenv("REDIS_URL")

@pytest.mark.skipif(not REDIS_URL, reason="REDIS_URL not set")
def test_publish_and_subscribe():
    client = EventClient(redis_url=REDIS_URL)
    stream_name = f"test-stream-{uuid.uuid4()}"
    group_name = "test-group"
    consumer_name = "test-consumer"

    # Create event
    event = InvokeEvent(
        source="test-source",
        data=InvokeCommandData(
            agent_target="legal",
            action="search",
            user_context=UserContext(user_id="u1", roles=["admin"])
        )
    )

    received_events = []
    stop_event = threading.Event()

    def handler(received_event):
        received_events.append(received_event)
        stop_event.set()

    # Start consumer in a thread
    def consume():
        # Using a modified consume_loop for testing that checks stop_event
        # For simplicity in this test, we just assume the client.consume_loop blocks
        # We will run it and hope it picks up the message quickly, then we kill the thread or let it timeout
        # Ideally, consume_loop should have a better stop mechanism, but for this integration test:
        pass

    # Actually, let's just publish first, then consume once to verify persistence
    message_id = client.publish_event(stream_name, event)
    assert message_id is not None

    # Now consume
    client._ensure_group(stream_name, group_name)
    
    # Read manually to avoid infinite loop in test
    streams = client.redis.xreadgroup(
        groupname=group_name,
        consumername=consumer_name,
        streams={stream_name: ">"},
        count=1
    )
    
    assert len(streams) > 0
    stream, messages = streams[0]
    assert len(messages) > 0
    msg_id, msg_data = messages[0]
    
    # Process using the helper to validate logic
    def assert_handler(e):
        assert e.id == event.id
        assert e.type == event.type
        assert e.data.agent_target == "legal"

    client._process_message(stream_name, group_name, msg_id, msg_data, assert_handler, model_class=InvokeEvent)
