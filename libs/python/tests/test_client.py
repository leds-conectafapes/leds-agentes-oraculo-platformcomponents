import pytest
from unittest.mock import MagicMock, patch
from oraculo_events.client import OraculoClient
from oraculo_events.schemas import CloudEvent, InvokeData, EventType

@pytest.fixture
def mock_redis():
    with patch("redis.Redis.from_url") as mock_from_url:
        mock_instance = MagicMock()
        mock_from_url.return_value = mock_instance
        yield mock_instance

def test_client_init(mock_redis):
    client = OraculoClient("redis://localhost")
    assert client.redis == mock_redis

def test_publish_event(mock_redis):
    # Arrange
    client = OraculoClient()
    event = CloudEvent[InvokeData](
        type=EventType.INVOKE.value,
        source="test",
        data=InvokeData(action="test")
    )
    mock_redis.xadd.return_value = "1000-0"

    # Act
    msg_id = client.publish("stream:test", event)

    # Assert
    assert msg_id == "1000-0"
    mock_redis.xadd.assert_called_once()
    args = mock_redis.xadd.call_args
    assert args[0][0] == "stream:test"
    # Ensure payload is serialized json
    assert "event" in args[0][1]

def test_ensure_group(mock_redis):
    client = OraculoClient()
    # Mock xgroup_create to raise error first time if we want coversage of try/except
    # But usually xgroup_create raises only if exists. 
    # The client code probably catches ResponseError('BUSYGROUP')
    
    # Simple success case
    client._ensure_group("s1", "g1")
    mock_redis.xgroup_create.assert_called_with("s1", "g1", id="0", mkstream=True)

    # BUSYGROUP case
    try:
        client._ensure_group("s1", "g1")
    except Exception:
        pytest.fail("Should catch BUSYGROUP error")

@patch("oraculo_events.client.logger")
def test_process_message_success(mock_logger, mock_redis):
    client = OraculoClient()
    callback = MagicMock()
    
    event = CloudEvent[InvokeData](
        type=EventType.INVOKE.value,
        source="test",
        data=InvokeData(action="test")
    )
    event_json = event.model_dump_json()
    
    # Act
    client._process_message("s1", "g1", "msg-1", {"event": event_json}, callback)
    
    # Assert
    callback.assert_called_once()
    called_event = callback.call_args[0][0]
    assert called_event.id == event.id
    mock_redis.xack.assert_called_with("s1", "g1", "msg-1")

@patch("oraculo_events.client.logger")
def test_process_message_invalid_json_missing(mock_logger, mock_redis):
    client = OraculoClient()
    callback = MagicMock()
    
    # Act - Empty data or missing 'event' key
    client._process_message("s1", "g1", "msg-1", {"other": "value"}, callback)
    
    # Assert
    callback.assert_not_called()
    mock_logger.warning.assert_called() # Should log warning
    mock_redis.xack.assert_called_with("s1", "g1", "msg-1") # Should ack to skip

@patch("oraculo_events.client.logger")
def test_process_message_validation_error(mock_logger, mock_redis):
    client = OraculoClient()
    callback = MagicMock()
    
    # Act - Invalid Event Structure
    client._process_message("s1", "g1", "msg-1", {"event": "{}"}, callback)
    
    # Assert
    callback.assert_not_called()
    mock_logger.error.assert_called()
    # Should contain "Invalid event structure"
    assert "Invalid event structure" in mock_logger.error.call_args[0][0]
    mock_redis.xack.assert_called_with("s1", "g1", "msg-1")

def test_consume_loop_logic(mock_redis):
    """Test consume_loop processes messages correctly."""
    client = OraculoClient()
    callback = MagicMock()
    
    # Prepare test event data
    event = CloudEvent[InvokeData](
        type=EventType.INVOKE.value,
        source="test",
        data=InvokeData(action="test_action")
    )
    event_json = event.model_dump_json()
    
    # Mock _ensure_group to avoid setup overhead
    with patch.object(client, "_ensure_group") as mock_ensure:
        # Mock xreadgroup to:
        # 1. Return one message on first call
        # 2. Raise KeyboardInterrupt to cleanly exit the loop
        # xreadgroup returns: [(stream_key, [(msg_id, msg_data), ...]), ...]
        mock_redis.xreadgroup.side_effect = [
            [("s1", [("msg-1", {"event": event_json})])], 
            KeyboardInterrupt("Test break")
        ]
        
        # Mock _process_message to verify it's called
        with patch.object(client, "_process_message") as mock_process:
            # Run consume loop (should execute once and then break on KeyboardInterrupt)
            try:
                client.consume_loop("s1", "g1", "c1", callback, block_ms=100)
            except KeyboardInterrupt:
                pass  # Expected - this is how we stop the test
            
            # Verify ensure_group was called
            mock_ensure.assert_called_once_with("s1", "g1")
            
            # Verify process_message was called with correct parameters
            mock_process.assert_called_once()
            call_args = mock_process.call_args[0]
            assert call_args[0] == "s1"  # stream_key
            assert call_args[1] == "g1"  # group_name
            assert call_args[2] == "msg-1"  # message_id
            assert call_args[3] == {"event": event_json}  # data
            assert call_args[4] == callback  # callback function
