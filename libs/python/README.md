# Oraculo Events Library

This library provides the shared integration contracts (CloudEvents) and a Redis Stream client for the Oraculo platform.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Publishing Events

```python
from oraculo_events.client import EventClient
from oraculo_events.schemas import InvokeEvent, InvokeCommandData, UserContext

client = EventClient(redis_url="redis://localhost:6379/0")

event = InvokeEvent(
    source="my-service",
    data=InvokeCommandData(
        agent_target="legal",
        action="search",
        user_context=UserContext(user_id="u123")
    )
)

client.publish_event("stream:commands:legal", event)
```

### Consuming Events

```python
def my_handler(event: InvokeEvent):
    print(f"Received task {event.data.task_id}")

client.consume_loop(
    stream_name="stream:commands:legal",
    group_name="my-group",
    consumer_name="consumer-1",
    handler=my_handler,
    model_class=InvokeEvent
)
```

## Testing

Run tests using Docker Compose:

```bash
docker compose -f ../../local/docker-compose.yml up python-events-test --build
```
