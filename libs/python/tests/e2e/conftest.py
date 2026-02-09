"""
E2E Test Configuration and Fixtures for Platform Components

This module provides shared fixtures for End-to-End testing:
- Redis client connected to Docker Compose local environment
- Unique stream key generator for test isolation
- Automatic cleanup of test streams
"""

import uuid
import pytest
import redis
from typing import Generator, List


@pytest.fixture(scope="function")
def redis_client() -> Generator[redis.Redis, None, None]:
    """
    Provide a Redis client connected to the Docker Compose local environment.
    
    Connection details:
    - Host: localhost
    - Port: 6379 (default Redis port from docker-compose.yml)
    - DB: 0 (default)
    
    Yields:
        redis.Redis: Connected Redis client
    """
    client = redis.Redis(
        host="localhost",
        port=6379,
        db=0,
        decode_responses=True
    )
    
    # Verify connection
    try:
        client.ping()
    except redis.ConnectionError:
        pytest.skip("Redis is not running. Start it with: docker-compose up -d redis")
    
    yield client
    client.close()


@pytest.fixture(scope="function")
def unique_stream_key() -> str:
    """
    Generate a unique stream key for test isolation.
    
    Format: stream:<type>:<agent>:test_<uuid>
    Example: stream:commands:legal:test_a1b2c3d4
    
    Returns:
        str: Unique stream key
    """
    test_id = str(uuid.uuid4())[:8]
    return f"test_{test_id}"


@pytest.fixture(scope="function", autouse=False)
def cleanup_streams(redis_client: redis.Redis) -> Generator[List[str], None, None]:
    """
    Track and cleanup streams created during tests.
    
    Usage:
        def test_something(redis_client, cleanup_streams):
            stream_key = "stream:commands:legal:test_abc123"
            cleanup_streams.append(stream_key)
            # ... test logic ...
            # stream will be automatically deleted after test
    
    Args:
        redis_client: Redis client fixture
    
    Yields:
        List[str]: List to append stream keys for cleanup
    """
    streams_to_cleanup: List[str] = []
    
    yield streams_to_cleanup
    
    # Cleanup: delete all tracked streams
    for stream_key in streams_to_cleanup:
        try:
            redis_client.delete(stream_key)
        except Exception as e:
            print(f"Warning: Failed to cleanup stream {stream_key}: {e}")


@pytest.fixture(scope="function")
def cleanup_consumer_groups(redis_client: redis.Redis) -> Generator[List[tuple], None, None]:
    """
    Track and cleanup consumer groups created during tests.
    
    Usage:
        def test_something(redis_client, cleanup_consumer_groups):
            cleanup_consumer_groups.append(("stream_key", "group_name"))
            # ... test logic ...
            # consumer group will be automatically destroyed after test
    
    Args:
        redis_client: Redis client fixture
    
    Yields:
        List[tuple]: List of (stream_key, group_name) tuples for cleanup
    """
    groups_to_cleanup: List[tuple] = []
    
    yield groups_to_cleanup
    
    # Cleanup: destroy all tracked consumer groups
    for stream_key, group_name in groups_to_cleanup:
        try:
            redis_client.xgroup_destroy(stream_key, group_name)
        except Exception as e:
            print(f"Warning: Failed to cleanup consumer group {group_name} on {stream_key}: {e}")
    
    # Also cleanup the streams themselves
    for stream_key, _ in groups_to_cleanup:
        try:
            redis_client.delete(stream_key)
        except Exception as e:
            print(f"Warning: Failed to cleanup stream {stream_key}: {e}")
