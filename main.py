import subprocess
import sys
import time

from celery.exceptions import TimeoutError as CeleryTimeoutError

from tasks import add, flaky_fetch, long_job_early, long_job_late, slow_square

WAIT_SECONDS = 30
JOB_SECONDS = 15
CRASH_WAIT_SECONDS = 150
AFTER_LATE_WAIT_SECONDS = 5
POLL_SECONDS = 0.5


def run_simple_task():
    result = add.delay(2, 3)
    print(f"add(2, 3): task id {result.id}")
    print(f"add(2, 3) = {result.get(timeout=WAIT_SECONDS)}")


def run_many_tasks():
    results = [slow_square.delay(n) for n in range(6)]
    print(f"slow_square for 0..5 = {[r.get(timeout=WAIT_SECONDS) for r in results]}")


def run_retry_success():
    started = time.monotonic()
    result = flaky_fetch.delay(2)
    attempt = result.get(timeout=WAIT_SECONDS)
    print(f"flaky_fetch(2): passed on attempt {attempt} after {time.monotonic() - started:.1f} s")


def run_retry_failure():
    result = flaky_fetch.delay(5)
    result.get(timeout=WAIT_SECONDS, propagate=False)
    print(f"flaky_fetch(5): state {result.state}, error: {result.result!r}")


def wait_until_started(results):
    while not all(r.state == "STARTED" for r in results):
        time.sleep(POLL_SECONDS)
    print("both jobs are running on the worker")


def restart_worker_hard():
    subprocess.run(["docker", "compose", "kill", "-s", "SIGKILL", "worker"], check=True)
    print("worker killed with SIGKILL")
    subprocess.run(["docker", "compose", "start", "worker"], check=True)
    print("worker started again")


def report_job(name, result, started, wait_seconds):
    try:
        value = result.get(timeout=wait_seconds)
    except CeleryTimeoutError:
        print(f"{name}: lost, no result after {time.monotonic() - started:.1f} s (state {result.state})")
        return
    print(f"{name}: {value} after {time.monotonic() - started:.1f} s")


def run_crash():
    started = time.monotonic()
    early = long_job_early.delay(JOB_SECONDS)
    late = long_job_late.delay(JOB_SECONDS)
    wait_until_started([early, late])
    restart_worker_hard()
    report_job("long_job_late (acks_late)", late, started, CRASH_WAIT_SECONDS)
    report_job("long_job_early (default ack)", early, started, AFTER_LATE_WAIT_SECONDS)


def main():
    scenario = sys.argv[1] if len(sys.argv) > 1 else "basic"
    if scenario == "retry":
        run_retry_success()
        run_retry_failure()
    elif scenario == "crash":
        run_crash()
    else:
        run_simple_task()
        run_many_tasks()


if __name__ == "__main__":
    main()
