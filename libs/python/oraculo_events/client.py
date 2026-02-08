import json
import logging
from typing import Any, Callable, Dict, Optional, Type, TypeVar
import redis
from pydantic import ValidationError
from .schemas import CloudEvent

T = TypeVar("T")

logger = logging.getLogger(__name__)

class OraculoClient:
    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        self.redis = redis.Redis.from_url(redis_url, decode_responses=True)

    def publish(self, stream_key: str, event: CloudEvent) -> str:
        """
        Publishes a CloudEvent to a Redis Stream.
        Returns the entry ID.
        """
        # Redis streams require a dictionary where values are strings/bytes.
        # We handle data payload by serializing the whole event to JSON or just the data field?
        # Standard approach: The 'message' in the stream entry is key-value pairs.
        # We will use a standard key "event" to store the full JSON cloud event, 
        # allowing for easy deserialization.
        
        event_json = event.model_dump_json()
        entry_id = self.redis.xadd(stream_key, {"event": event_json})
        logger.debug(f"Published event {event.id} to {stream_key}. EntryID: {entry_id}")
        return str(entry_id)

    def consume_loop(
        self,
        stream_key: str,
        group_name: str,
        consumer_name: str,
        callback: Callable[[CloudEvent], None],
        batch_size: int = 10,
        block_ms: int = 5000,
        event_model_class: Type[T] = Any # Type of the 'data' field payload
    ):
        """
        Blocking loop to consume events from a Redis Stream group.
        """
        # Create consumer group if not exists
        try:
            self.redis.xgroup_create(stream_key, group_name, id="0", mkstream=True)
        except redis.exceptions.ResponseError as e:
            if "BUSYGROUP" not in str(e):
                raise

        logger.info(f"Starting consumer loop: {group_name}:{consumer_name} on {stream_key}")

        while True:
            try:
                # Read new messages
                streams = self.redis.xreadgroup(
                    groupname=group_name,
                    consumername=consumer_name,
                    streams={stream_key: ">"},
                    count=batch_size,
                    block=block_ms
                )

                if not streams:
                    continue

                for _, messages in streams:
                    for message_id, data in messages:
                        try:
                            # Parse event
                            event_json = data.get("event")
                            if not event_json:
                                logger.warning(f"Skipping empty message {message_id}")
                                self.redis.xack(stream_key, group_name, message_id)
                                continue

                            # Restore generic type if possible (naive approach)
                            # In a real scenario, we might peek at 'type' to decide the model
                            # For now, we rely on Pydantic's adapter or just raw dict if generic
                            
                            # We construct the CloudEvent. 
                            # If T is known, Pydantic might validate it if we pass strict parsing
                            # But Generic instantiation at runtime is tricky. 
                            # We default to parsing as CloudEvent[Dict] or similar.
                            
                            event = CloudEvent.model_validate_json(event_json)

                            # Invoke callback
                            callback(event)

                            # Ack
                            self.redis.xack(stream_key, group_name, message_id)
                        
                        except ValidationError as ve:
                            logger.error(f"Invalid event structure in {message_id}: {ve}")
                            # Dead Letter Queue logic could go here
                            self.redis.xack(stream_key, group_name, message_id) # Ack anyway to avoid stuck loop? Or define retry?
                        except Exception as e:
                            logger.error(f"Error processing message {message_id}: {e}")
                            # Keep it pending? Or Ack?
                            
            except Exception as e:
                logger.error(f"Consumer loop error: {e}")
                # Backoff?
