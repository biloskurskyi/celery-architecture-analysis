from tasks import add, slow_square

WAIT_SECONDS = 30


def run_simple_task():
    result = add.delay(2, 3)
    print(f"add(2, 3): task id {result.id}")
    print(f"add(2, 3) = {result.get(timeout=WAIT_SECONDS)}")


def run_many_tasks():
    results = [slow_square.delay(n) for n in range(6)]
    print(f"slow_square for 0..5 = {[r.get(timeout=WAIT_SECONDS) for r in results]}")


def main():
    run_simple_task()
    run_many_tasks()


if __name__ == "__main__":
    main()
