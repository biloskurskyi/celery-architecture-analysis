import csv
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

DIAGRAMS_DIR = Path("results/diagrams")
STATIC_TABLE = Path("results/static/static_by_package.csv")
STATIC_ROWS = 13
FONT_SIZE = 10
BLUE = "#dbe7f7"
YELLOW = "#fdf1c7"
GREEN = "#dff2df"
GREY = "#eeeeee"
EDGE = "#1f3b63"
DPI = 170


def new_canvas(width, height):
    figure = Figure(figsize=(width, height))
    axes = figure.subplots()
    axes.set_xlim(0, width)
    axes.set_ylim(0, height)
    axes.axis("off")
    return figure, axes


def save(figure, name):
    DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)
    figure.savefig(DIAGRAMS_DIR / name, dpi=DPI, bbox_inches="tight")


def box(axes, x, y, width, height, label, fill=BLUE, stereotype=""):
    axes.add_patch(FancyBboxPatch((x, y), width, height, boxstyle="round,pad=0.02", facecolor=fill, edgecolor=EDGE, linewidth=1.2))
    text = f"«{stereotype}»\n{label}" if stereotype else label
    axes.text(x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=FONT_SIZE)


def frame(axes, x, y, width, height, label):
    axes.add_patch(Rectangle((x, y), width, height, facecolor="none", edgecolor=EDGE, linewidth=1, linestyle="--"))
    axes.text(x + 0.1, y + height - 0.12, label, ha="left", va="top", fontsize=FONT_SIZE, fontweight="bold")


def arrow(axes, start, end, label="", dashed=False, offset=(0, 0.12), curve=0.0):
    style = "--" if dashed else "-"
    axes.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=13, linewidth=1.1, linestyle=style,
                                   color=EDGE, connectionstyle=f"arc3,rad={curve}"))
    middle_x = (start[0] + end[0]) / 2 + offset[0]
    middle_y = (start[1] + end[1]) / 2 + offset[1]
    axes.text(middle_x, middle_y, label, ha="center", va="bottom", fontsize=FONT_SIZE - 1.5)


def draw_context():
    figure, axes = new_canvas(11, 5.6)
    box(axes, 0.1, 2.3, 2.6, 1.0, "Застосунок\n(Django, FastAPI, скрипт)", GREY, "клієнт")
    box(axes, 4.2, 2.1, 2.6, 1.4, "Celery\nчерга задач", BLUE, "система")
    box(axes, 4.2, 4.3, 2.6, 0.9, "Брокер повідомлень\nRedis / RabbitMQ / SQS", YELLOW, "зовнішня система")
    box(axes, 8.3, 2.3, 2.4, 1.0, "Сховище результатів\nRedis / БД / RPC", YELLOW, "зовнішня система")
    box(axes, 4.2, 0.3, 2.6, 0.9, "Моніторинг\nFlower, Prometheus", GREEN, "зовнішня система")
    box(axes, 0.3, 0.3, 2.2, 0.9, "Розробник,\nадміністратор", GREY, "людина")
    arrow(axes, (2.7, 2.8), (4.2, 2.8), "ставить задачу\n.delay()")
    arrow(axes, (5.2, 3.5), (5.2, 4.3), "повідомлення", offset=(-0.75, -0.1))
    arrow(axes, (5.9, 4.3), (5.9, 3.5), "доставка", offset=(0.6, -0.1))
    arrow(axes, (6.8, 2.8), (8.3, 2.8), "стан і результат")
    arrow(axes, (5.5, 2.1), (5.5, 1.2), "події", offset=(0.4, -0.1), dashed=True)
    arrow(axes, (2.5, 0.75), (4.2, 0.75), "дивиться, керує")
    arrow(axes, (9.5, 2.3), (2.0, 2.3), "читає результат", dashed=True, curve=-0.25, offset=(2.9, -0.95))
    save(figure, "context.png")


def draw_components():
    figure, axes = new_canvas(13, 7.2)
    frame(axes, 0.2, 3.9, 3.9, 3.1, "Процес клієнта")
    box(axes, 0.5, 5.7, 3.3, 0.8, "celery.app.task\nTask.apply_async", BLUE, "component")
    box(axes, 0.5, 4.7, 3.3, 0.8, "celery.canvas\nsignature, group, chord", BLUE, "component")
    box(axes, 0.5, 4.0, 3.3, 0.6, "celery.app.amqp", BLUE)
    frame(axes, 4.6, 5.0, 3.6, 2.0, "Транспорт")
    box(axes, 4.9, 5.2, 3.0, 1.2, "kombu\nProducer, Consumer,\nтранспорти", GREEN, "library")
    box(axes, 4.9, 3.4, 3.0, 1.0, "Брокер\nRedis / RabbitMQ", YELLOW, "external")
    frame(axes, 8.7, 2.2, 4.1, 4.8, "Процес воркера")
    box(axes, 9.0, 5.7, 3.5, 0.8, "celery.worker.consumer\nConsumer + bootsteps", BLUE, "component")
    box(axes, 9.0, 4.7, 3.5, 0.8, "celery.worker.strategy,\nrequest.Request", BLUE, "component")
    box(axes, 9.0, 3.7, 3.5, 0.8, "celery.concurrency\nprefork (billiard), threads…", BLUE, "component")
    box(axes, 9.0, 2.4, 3.5, 1.0, "celery.app.trace\nвиконання функції задачі", BLUE, "component")
    box(axes, 9.0, 0.5, 3.5, 1.0, "celery.backends\nRedis, БД, RPC…", BLUE, "component")
    box(axes, 4.9, 0.5, 3.0, 1.0, "Сховище результатів", YELLOW, "external")
    box(axes, 0.5, 2.2, 3.3, 0.9, "celery.beat\nрозклад", BLUE, "component")
    box(axes, 0.5, 0.5, 3.3, 1.0, "celery.events → Flower", GREEN, "component")
    arrow(axes, (3.8, 4.3), (4.9, 5.5), "publish", offset=(0.12, -0.75))
    arrow(axes, (6.4, 5.2), (6.4, 4.4), "AMQP / Redis", offset=(0.85, -0.15))
    arrow(axes, (7.9, 3.9), (9.0, 6.0), "доставка", offset=(-0.15, -1.55))
    arrow(axes, (10.75, 5.7), (10.75, 5.5), "")
    arrow(axes, (10.75, 4.7), (10.75, 4.5), "")
    arrow(axes, (10.75, 3.7), (10.75, 3.4), "")
    arrow(axes, (10.75, 2.4), (10.75, 1.5), "store_result", offset=(0.9, -0.15))
    arrow(axes, (9.0, 1.0), (7.9, 1.0), "запис")
    arrow(axes, (2.15, 3.1), (4.9, 3.8), "задачі за розкладом", offset=(-1.0, 0.2))
    arrow(axes, (9.0, 2.6), (3.8, 1.0), "події", dashed=True, offset=(0, 0.15))
    arrow(axes, (5.3, 1.5), (4.0, 3.9), "AsyncResult.get()", dashed=True, offset=(-0.4, -1.1))
    save(figure, "components.png")


def draw_sequence():
    lifelines = ["Клієнт\n(main.py)", "Task /\napp.amqp", "kombu\nProducer", "Брокер\n(Redis)", "Worker\nConsumer", "Пул\n(процес)", "Result\nbackend"]
    messages = [
        (0, 1, "delay(2, 3)", False),
        (1, 2, "send_task_message()", False),
        (2, 3, "publish(повідомлення)", False),
        (1, 0, "AsyncResult(id)", True),
        (3, 4, "доставка повідомлення", False),
        (4, 4, "strategy → Request", False),
        (4, 5, "apply_async(trace_task)", False),
        (4, 3, "ack (звичайний режим)", False),
        (5, 5, "виконує add(2, 3)", False),
        (5, 6, "store_result(SUCCESS, 5)", False),
        (5, 4, "готово", True),
        (4, 3, "ack (якщо acks_late)", True),
        (0, 6, "result.get()", False),
        (6, 0, "5", True),
    ]
    step = 0.62
    height = 1.6 + step * len(messages)
    figure, axes = new_canvas(13.5, height)
    xs = [1.0 + 1.9 * index for index in range(len(lifelines))]
    for x, name in zip(xs, lifelines):
        box(axes, x - 0.75, height - 0.95, 1.5, 0.8, name, BLUE)
        axes.plot([x, x], [0.2, height - 0.95], color=EDGE, linestyle=":", linewidth=1)
    for index, (source, target, label, dashed) in enumerate(messages):
        y = height - 1.5 - step * index
        if source == target:
            axes.text(xs[source] + 0.12, y, f"↻ {label}", ha="left", va="center", fontsize=FONT_SIZE - 1,
                      bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
            continue
        arrow(axes, (xs[source], y), (xs[target], y), label, dashed=dashed, offset=(0, 0.03))
    save(figure, "sequence.png")


def draw_states():
    figure, axes = new_canvas(13.5, 5.4)
    positions = {
        "PENDING": (0.7, 2.2), "RECEIVED": (4.0, 2.2), "STARTED": (7.3, 2.2),
        "SUCCESS": (11.4, 4.0), "FAILURE": (11.4, 2.2), "RETRY": (7.3, 0.2), "REVOKED": (4.0, 4.2),
    }
    fills = {"SUCCESS": GREEN, "FAILURE": "#f7dcdc", "REVOKED": GREY, "RETRY": YELLOW}
    for name, (x, y) in positions.items():
        box(axes, x, y, 1.7, 0.8, name, fills.get(name, BLUE))
    axes.plot([0.25], [2.6], marker="o", color=EDGE, markersize=9)
    arrow(axes, (0.3, 2.6), (0.7, 2.6))
    arrow(axes, (2.4, 2.6), (4.0, 2.6), "воркер\nотримав", offset=(0, 0.05))
    arrow(axes, (5.7, 2.6), (7.3, 2.6), "почав\nвиконувати", offset=(0, 0.05))
    arrow(axes, (9.0, 2.9), (11.4, 4.3), "функція повернула\nрезультат", offset=(-0.9, 0.1))
    arrow(axes, (9.0, 2.6), (11.4, 2.6), "виняток,\nспроби скінчились", offset=(0, 0.05))
    arrow(axes, (8.5, 2.2), (8.5, 1.0), "виняток,\nє ще спроби", offset=(1.0, -0.3))
    arrow(axes, (7.3, 0.6), (4.85, 2.2), "нова спроба\nпісля паузи", offset=(-1.1, -0.5))
    arrow(axes, (4.85, 3.0), (4.85, 4.2), "скасували", offset=(0.75, -0.15))
    save(figure, "states.png")


def draw_deployment():
    figure, axes = new_canvas(12, 5.8)
    frame(axes, 3.3, 0.3, 8.4, 5.2, "Docker Compose (мережа стенда)")
    box(axes, 0.2, 3.6, 2.4, 1.1, "main.py\nклієнт (uv run)", GREY, "host")
    box(axes, 0.2, 1.0, 2.4, 1.1, "Браузер\nlocalhost:5555", GREY, "host")
    box(axes, 6.2, 2.3, 2.4, 1.2, "redis:7-alpine\nброкер + результати\nпорт 6390 → 6379", YELLOW, "container")
    box(axes, 3.7, 4.0, 2.6, 1.1, "worker\ncelery worker\n--concurrency=2", BLUE, "container")
    box(axes, 8.8, 4.0, 2.6, 1.1, "beat\ncelery beat\nheartbeat / 10 с", BLUE, "container")
    box(axes, 6.1, 0.6, 2.6, 1.1, "flower\nпорт 5555", GREEN, "container")
    arrow(axes, (2.6, 4.0), (6.2, 3.1), "задачі, результати\nlocalhost:6390", offset=(-0.05, -0.8))
    arrow(axes, (5.0, 4.0), (6.6, 3.5), "")
    arrow(axes, (10.1, 4.0), (8.4, 3.5), "")
    arrow(axes, (7.4, 1.7), (7.4, 2.3), "")
    arrow(axes, (2.6, 1.4), (6.1, 1.1), "HTTP")
    save(figure, "deployment.png")


def draw_static_metrics():
    with open(STATIC_TABLE, newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["kind"] != "total"][:STATIC_ROWS]
    names = [row["name"] for row in rows]
    figure = Figure(figsize=(11, 4.2))
    size_axes, complexity_axes = figure.subplots(1, 2)
    size_axes.barh(names, [int(row["sloc"]) for row in rows], color="#1f4e9c")
    size_axes.invert_yaxis()
    size_axes.set_xlabel("рядків коду (SLOC)")
    complexity_axes.barh(names, [float(row["cc_avg"]) for row in rows], color="#c9862b")
    complexity_axes.invert_yaxis()
    complexity_axes.set_xlabel("середня цикломатична складність")
    figure.tight_layout()
    figure.savefig(DIAGRAMS_DIR / "static_metrics.png", dpi=DPI, bbox_inches="tight")


def main():
    draw_context()
    draw_components()
    draw_sequence()
    draw_states()
    draw_deployment()
    draw_static_metrics()


if __name__ == "__main__":
    main()
