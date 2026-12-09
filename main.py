import csv
import os
import subprocess
import sys
import time
from pathlib import Path

from celery import chord, group
from celery.exceptions import TimeoutError as CeleryTimeoutError
from matplotlib.figure import Figure

from tasks import add, app, flaky_fetch, long_job_early, long_job_late, slow_square, timed_job, total

WAIT_SECONDS = 30
JOB_SECONDS = 15
CRASH_WAIT_SECONDS = 150
AFTER_LATE_WAIT_SECONDS = 5
POLL_SECONDS = 0.5
RESULTS_DIR = Path("results")
BENCH_TASKS = 40
BENCH_TASK_SECONDS = 0.5
BENCH_CONCURRENCY = (1, 2, 4)
DEFAULT_CONCURRENCY = 2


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


def run_group():
    started = time.monotonic()
    squares = group(slow_square.s(n) for n in range(4))().get(timeout=WAIT_SECONDS)
    print(f"group of 4 slow_square = {squares} after {time.monotonic() - started:.1f} s")


def run_chord():
    result = chord(slow_square.s(n) for n in range(4))(total.s())
    print(f"chord: sum of squares 0..3 = {result.get(timeout=WAIT_SECONDS)}")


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
        return [name, "lost", ""]
    seconds = time.monotonic() - started
    print(f"{name}: {value} after {seconds:.1f} s")
    return [name, "done", f"{seconds:.1f}"]


def save_table(name, header, rows):
    RESULTS_DIR.mkdir(exist_ok=True)
    with open(RESULTS_DIR / name, "w", newline="") as file:
        csv.writer(file).writerows([header, *rows])


def run_crash():
    started = time.monotonic()
    early = long_job_early.delay(JOB_SECONDS)
    late = long_job_late.delay(JOB_SECONDS)
    wait_until_started([early, late])
    restart_worker_hard()
    rows = [
        report_job("long_job_late (acks_late)", late, started, CRASH_WAIT_SECONDS),
        report_job("long_job_early (default ack)", early, started, AFTER_LATE_WAIT_SECONDS),
    ]
    save_table("crash.csv", ["task", "outcome", "seconds_from_start"], rows)


def start_worker(concurrency):
    env = {**os.environ, "WORKER_CONCURRENCY": str(concurrency)}
    subprocess.run(["docker", "compose", "up", "-d", "--force-recreate", "worker"], check=True, env=env)
    while not app.control.inspect(timeout=1).ping():
        time.sleep(POLL_SECONDS)


def measure(concurrency):
    start_worker(concurrency)
    started = time.monotonic()
    results = [timed_job.delay(time.time(), BENCH_TASK_SECONDS) for _ in range(BENCH_TASKS)]
    waits = [r.get(timeout=WAIT_SECONDS * 2) for r in results]
    seconds = time.monotonic() - started
    row = [concurrency, f"{seconds:.1f}", f"{BENCH_TASKS / seconds:.2f}", f"{sum(waits) / len(waits):.1f}", f"{max(waits):.1f}"]
    print(f"concurrency {concurrency}: {BENCH_TASKS} tasks in {row[1]} s, {row[2]} tasks/s, mean wait {row[3]} s")
    return row


def save_bench_figure(rows):
    figure = Figure(figsize=(7, 4))
    axes = figure.subplots()
    axes.bar([str(row[0]) for row in rows], [float(row[2]) for row in rows], color="#1f4e9c")
    axes.set_xlabel("worker processes")
    axes.set_ylabel("tasks per second")
    axes.set_title(f"{BENCH_TASKS} tasks, {BENCH_TASK_SECONDS} s each")
    figure.savefig(RESULTS_DIR / "bench.png", dpi=150, bbox_inches="tight")


def run_bench():
    rows = [measure(concurrency) for concurrency in BENCH_CONCURRENCY]
    start_worker(DEFAULT_CONCURRENCY)
    save_table("bench.csv", ["processes", "total_seconds", "tasks_per_second", "mean_wait_seconds", "max_wait_seconds"], rows)
    save_bench_figure(rows)


def main():
    scenario = sys.argv[1] if len(sys.argv) > 1 else "basic"
    if scenario == "retry":
        run_retry_success()
        run_retry_failure()
    elif scenario == "crash":
        run_crash()
    elif scenario == "canvas":
        run_group()
        run_chord()
    elif scenario == "bench":
        run_bench()
    else:
        run_simple_task()
        run_many_tasks()


if __name__ == "__main__":
    main()
