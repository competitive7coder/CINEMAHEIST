"""
activity_queue.py — Apache Kafka + Fallback Async Batch Queue for Activity Writes.

Architecture:
  - Primary (when Kafka is running on localhost:9092):
      Producer: FastAPI enqueues JSON event to Kafka topic `activity-events` (<2ms).
      Consumer: Background worker polls batches (up to 50 events / 2s) and runs
                bulk `Activity.insert_many(batch)` into MongoDB.
  - Graceful Fallback (if Docker/Kafka is stopped):
      Automatically falls back to in-process `asyncio.Queue` batching so the app
      never crashes.
"""

import asyncio
import json
import os
import ssl
from datetime import datetime
from typing import List
from beanie import PydanticObjectId
from bson import DBRef
from app.models.activity import Activity

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_USERNAME = os.getenv("KAFKA_USERNAME", "")
KAFKA_PASSWORD = os.getenv("KAFKA_PASSWORD", "")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "activity-events")
KAFKA_GROUP_ID = "cinemaheist-activity-workers"


def _kafka_security_kwargs() -> dict:
    """Returns SASL_SSL config when cloud Kafka credentials are set (e.g. Upstash/Confluent)."""
    if KAFKA_USERNAME and KAFKA_PASSWORD:
        return {
            "security_protocol": "SASL_SSL",
            "sasl_mechanism": "SCRAM-SHA-256",
            "sasl_plain_username": KAFKA_USERNAME,
            "sasl_plain_password": KAFKA_PASSWORD,
            "ssl_context": ssl.create_default_context(),
        }
    return {}


class ActivityWriteQueue:
    def __init__(self, batch_size: int = 50, flush_interval: float = 2.0):
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self._queue: asyncio.Queue[Activity] = asyncio.Queue()
        self._worker_task: asyncio.Task | None = None
        self._producer = None
        self._kafka_checked = False
        self._use_kafka = False

    async def _init_kafka(self) -> None:
        if self._kafka_checked:
            return
        self._kafka_checked = True
        producer = None
        try:
            from aiokafka import AIOKafkaProducer
            producer = AIOKafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                request_timeout_ms=1500,
                **_kafka_security_kwargs(),
            )
            await asyncio.wait_for(producer.start(), timeout=2.0)
            self._producer = producer
            self._use_kafka = True
            print(f"[ActivityQueue] Connected to Apache Kafka ({KAFKA_BOOTSTRAP_SERVERS})")
        except Exception:
            if producer is not None:
                try:
                    await producer.stop()
                except Exception:
                    pass
            self._use_kafka = False
            print("[ActivityQueue] Kafka not reachable — using in-memory asyncio.Queue fallback")

    def ensure_started(self) -> None:
        if self._worker_task is None or self._worker_task.done():
            coro = self._kafka_consumer_worker() if self._use_kafka else self._memory_worker()
            self._worker_task = asyncio.create_task(coro)

    async def enqueue(self, activity: Activity) -> None:
        await self._init_kafka()
        self.ensure_started()

        if self._use_kafka and self._producer is not None:
            try:
                user_ref = activity.user_id
                uid = str(user_ref.id) if hasattr(user_ref, "id") else str(user_ref)
                event = {
                    "id": str(activity.id),
                    "user_id": uid,
                    "action_type": activity.action_type,
                    "movie_id": activity.movie_id,
                    "movie_title": activity.movie_title,
                    "movie_poster_path": activity.movie_poster_path,
                    "timestamp": activity.timestamp.isoformat(),
                }
                await self._producer.send(KAFKA_TOPIC, value=event)
                return
            except Exception as e:
                print(f"[ActivityQueue] Kafka send failed, falling back to memory queue: {e}")

        await self._queue.put(activity)

    async def _flush(self, batch: List[Activity]) -> None:
        if not batch:
            return
        try:
            await Activity.insert_many(batch)
        except Exception as e:
            print(f"[ActivityQueue] Batch insert failed ({len(batch)} items): {e}")

    async def _kafka_consumer_worker(self) -> None:
        from aiokafka import AIOKafkaConsumer

        consumer = AIOKafkaConsumer(
            KAFKA_TOPIC,
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            group_id=KAFKA_GROUP_ID,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            auto_offset_reset="latest",
            **_kafka_security_kwargs(),
        )
        try:
            await consumer.start()
            while True:
                records = await consumer.getmany(
                    timeout_ms=int(self.flush_interval * 1000),
                    max_records=self.batch_size,
                )
                batch: List[Activity] = []
                for _tp, msgs in records.items():
                    for msg in msgs:
                        d = msg.value
                        batch.append(
                            Activity(
                                id=PydanticObjectId(d["id"]),
                                user_id=DBRef("users", PydanticObjectId(d["user_id"])),
                                action_type=d["action_type"],
                                movie_id=d["movie_id"],
                                movie_title=d["movie_title"],
                                movie_poster_path=d.get("movie_poster_path"),
                                timestamp=datetime.fromisoformat(d["timestamp"]),
                            )
                        )
                await self._flush(batch)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"[ActivityQueue] Kafka consumer error: {e}")
        finally:
            await consumer.stop()

    async def _memory_worker(self) -> None:
        while True:
            batch: List[Activity] = []
            try:
                first = await asyncio.wait_for(self._queue.get(), timeout=self.flush_interval)
                batch.append(first)
                while len(batch) < self.batch_size:
                    try:
                        batch.append(self._queue.get_nowait())
                    except asyncio.QueueEmpty:
                        break
                await self._flush(batch)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                while not self._queue.empty():
                    batch.append(self._queue.get_nowait())
                await self._flush(batch)
                break
            except Exception as e:
                print(f"[ActivityQueue] Worker error: {e}")


activity_queue = ActivityWriteQueue(batch_size=50, flush_interval=2.0)
