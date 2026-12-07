import os
import time

from celery import Celery

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6390/0")
HEARTBEAT_SECONDS = 10.0

app = Celery("tasks", broker=REDIS_URL, backend=REDIS_URL)
app.conf.beat_schedule = {
    "heartbeat": {"task": "tasks.heartbeat", "schedule": HEARTBEAT_SECONDS},
}


@app.task
def add(x, y):
    return x + y


@app.task
def slow_square(x):
    time.sleep(1)
    return x * x


@app.task
def heartbeat():
    return time.strftime("%H:%M:%S")
