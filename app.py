import asyncio
import json
import os
import random
import uuid
from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from worker import MIN_GAP_SECONDS, run_ig_action

app = FastAPI()
templates = Jinja2Templates(directory="templates")
DATA_FILE = "data.json"
DEFAULT_DELAY = 60

ACTIVE_LOOPS: dict[str, asyncio.Task] = {}


def normalize_gap(gap: int) -> int:
    try:
        val = int(gap)
    except (TypeError, ValueError):
        val = DEFAULT_DELAY
    return max(MIN_GAP_SECONDS, val)


def load_data() -> dict:
    if not os.path.exists(DATA_FILE):
        return {"session_id": "", "threads": [], "tasks": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def set_task_state(task_id: str, **updates):
    data = load_data()
    for t in data["tasks"]:
        if t["id"] == task_id:
            t.update(updates)
            break
    save_data(data)


async def loop_worker(task_id: str):
    while True:
        data = load_data()
        task = next((t for t in data["tasks"] if t["id"] == task_id), None)
        session_id = data.get("session_id", "").strip()

        if not task or not task.get("running"):
            break

        if not session_id:
            set_task_state(task_id, running=False, status="Stopped: Session ID missing")
            break

        set_task_state(task_id, status="Running")

        try:
            await run_ig_action(
                session_id=session_id,
                thread_id=task["thread_id"],
                action=task["action"],
                value=task["value"],
            )
        except Exception as e:
            set_task_state(task_id, running=False, status=f"Stopped on error: {str(e)[:60]}")
            break

        base_gap = normalize_gap(task.get("delay", DEFAULT_DELAY))
        jitter = random.randint(10, 25)
        total_wait = base_gap + jitter
        set_task_state(task_id, status=f"Waiting ~{total_wait}s...")

        for _ in range(total_wait):
            current = load_data()
            cur_task = next((t for t in current["tasks"] if t["id"] == task_id), None)
            if not cur_task or not cur_task.get("running"):
                set_task_state(task_id, running=False, status="Stopped")
                ACTIVE_LOOPS.pop(task_id, None)
                return
            await asyncio.sleep(1)

    ACTIVE_LOOPS.pop(task_id, None)


def start_task_loop(task_id: str):
    set_task_state(task_id, running=True, status="Starting...")
    if task_id in ACTIVE_LOOPS and not ACTIVE_LOOPS[task_id].done():
        return
    ACTIVE_LOOPS[task_id] = asyncio.create_task(loop_worker(task_id))


@app.get("/")
def home(request: Request):
    data = load_data()
    return templates.TemplateResponse("index.html", {"request": request, "data": data})


@app.post("/session")
def update_session(session_id: str = Form(...)):
    data = load_data()
    data["session_id"] = session_id.strip()
    save_data(data)
    return RedirectResponse("/", status_code=303)


@app.post("/task/add")
def add_and_start_task(
    thread_label: str = Form(""),
    thread_id: str = Form(...),
    action: str = Form(...),
    value: str = Form(...),
    delay: int = Form(DEFAULT_DELAY),
):
    data = load_data()
    tid = thread_id.strip()

    if not any(th["thread_id"] == tid for th in data["threads"]):
        data["threads"].append(
            {"thread_id": tid, "label": thread_label.strip() or f"Group {tid}"}
        )

    safe_gap = normalize_gap(delay)
    task_id = str(uuid.uuid4())[:8]
    data["tasks"].insert(
        0,
        {
            "id": task_id,
            "thread_id": tid,
            "action": action,
            "value": value.strip(),
            "delay": safe_gap,
            "running": True,
            "status": "Starting...",
        },
    )
    save_data(data)
    start_task_loop(task_id)
    return RedirectResponse("/", status_code=303)


@app.post("/task/{task_id}/start")
def start_task(task_id: str):
    start_task_loop(task_id)
    return RedirectResponse("/", status_code=303)


@app.post("/task/{task_id}/stop")
def stop_task(task_id: str):
    set_task_state(task_id, running=False, status="Stopping...")
    return RedirectResponse("/", status_code=303)
