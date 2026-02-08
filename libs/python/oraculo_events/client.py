import json
import uuid
import logging
from typing import Callable, Any, Dict, Optional, Type, TypeVar
from pydantic import BaseModel, ValidationError
import redis
import time

from .schemas import OraculoBaseEvent, InvokeEvent, AgentResponseEvent, AgentErrorEvent, AuditEvent

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=OraculoBaseEvent)

class EventClient:
    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        self.redis = redis.Redis.from_url(redis_url, decode_responses=True)

    def publish_event(self, stream_name: str, event: OraculoBaseEvent) -> str:
        """Publishes a Pydantic event to a Redis Stream."""
        try:
            # We serialize the full event to JSON and put it in a field called 'event'
            # inside the stream entry. This keeps structure intact.
            event_json = event.model_dump_json()
            message_id = self.redis.xadd(stream_name, {"event": event_json})
            logger.info(f"Published event {event.id} to stream {stream_name} with ID {message_id}")
            return message_id
        except Exception as e:
            logger.error(f"Failed to publish to stream {stream_name}: {e}")
            raise

    def consume_loop(
        self,
        stream_name: str,
        group_name: str,
        consumer_name: str,
        handler: Callable[[Dict[str, Any]], None],
        batch_count: int = 10,
        model_class: Optional[Type[T]] = None
    ):
        """
        Consumes events from a stream group indefinitely.
        
        Args:
            stream_name: Name of the Redis Stream
            group_name: Consumer Group Name
            consumer_name: Unique name for this consumer instance
            handler: Function to process the event
            batch_count: Number of messages to read at once
            model_class: Optional Pydantic model to parse the event into before calling handler
        """
        self._ensure_group(stream_name, group_name)
        
        logger.info(f"Starting consumer loop for stream {stream_name} group {group_name}")

        while True:
            try:
                # Read new messages
                streams = self.redis.xreadgroup(
                    groupname=group_name,
                    consumername=consumer_name,
                    streams={stream_name: ">"},
                    count=batch_count,
                    block=2000
                )

                if not streams:
                    continue

                for _, messages in streams:
                    for message_id, data in messages:
                        self._process_message(stream_name, group_name, message_id, data, handler, model_class)

            except redis.ConnectionError:
                logger.error("Redis connection lost, retrying in 5s...")
                time.sleep(5)
            except Exception as e:
                logger.error(f"Unexpected error in consumer loop: {e}")
                time.sleep(1)

    def _ensure_group(self, stream_name: str, group_name: str):
        try:
            self.redis.xgroup_create(stream_name, group_name, id="0", mkstream=True)
            logger.info(f"Created consumer group {group_name} for stream {stream_name}")
        except redis.ResponseError as e:
            if "BUSYGROUP" in str(e):
                pass
            else:
                raise

    def _process_message(self, stream_name, group_name, message_id, data, handler, model_class):
        try:
            raw_event = data.get("event")
            if not raw_event:
                logger.warning(f"Message {message_id} in {stream_name} missing 'event' field")
                # Ack to skip invalid message
                self.redis.xack(stream_name, group_name, message_id)
                return

            event_dict = json.loads(raw_event)

            if model_class:
                try:
                    event_obj = model_class.model_validate(event_dict)
                    handler(event_obj)
                except ValidationError as ve:
                    logger.error(f"Event validation failed: {ve}")
                    # Optionally handle DLQ here
            else:
                handler(event_dict)

            # Acknowledge
            self.redis.xack(stream_name, group_name, message_id)

        except json.JSONDecodeError:
            logger.error(f"Failed to decode JSON from message {message_id}")
            self.redis.xack(stream_name, group_name, message_id)
        except Exception as e:
            logger.error(f"Error processing message {message_id}: {e}")
            # Do NOT ack if it was an application error, so it can be retried 
            # (or implement retry logic here)
