import os
import time

from celery import Celery

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6390/0")
HEARTBEAT_SECONDS = 10.0
VISIBILITY_TIMEOUT_SECONDS = 20
MAX_RETRIES = 3

app = Celery("tasks", broker=REDIS_URL, backend=REDIS_URL)
app.conf.beat_schedule = {
    "heartbeat": {"task": "tasks.heartbeat", "schedule": HEARTBEAT_SECONDS},
}
app.conf.task_track_started = True
app.conf.broker_transport_options = {"visibility_timeout": VISIBILITY_TIMEOUT_SECONDS}
app.conf.result_backend_transport_options = {"visibility_timeout": VISIBILITY_TIMEOUT_SECONDS}
app.conf.visibility_timeout = VISIBILITY_TIMEOUT_SECONDS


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


@app.task(
    bind=True,
    autoretry_for=(ConnectionError,),
    retry_backoff=1,
    retry_jitter=False,
    max_retries=MAX_RETRIES,
)
def flaky_fetch(self, fail_times):
    attempt = self.request.retries + 1
    if self.request.retries < fail_times:
        raise ConnectionError(f"attempt {attempt}: service is not answering")
    return attempt


@app.task
def long_job_early(seconds):
    time.sleep(seconds)
    return "done"


@app.task(bind=True, acks_late=True, reject_on_worker_lost=True)
def long_job_late(self, seconds):
    time.sleep(seconds)
    return {"result": "done", "redelivered": bool(self.request.delivery_info.get("redelivered"))}


@app.task
def total(values):
    return sum(values)


@app.task
def timed_job(sent_at, seconds):
    waited = time.time() - sent_at
    time.sleep(seconds)
    return waited
