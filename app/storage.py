#Author: Alaa Karzoun
#Date: 1/10/2026

from __future__ import annotations

from pathlib import Path
from typing import List, Optional
import json

from .models import Task, ExtractedTasks, Plan

DATA_DIR = Path(__file__).resolve().parent / "data"
TASKS_FILE = DATA_DIR / "tasks.json"
PLAN_FILE = DATA_DIR / "plan.json"


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_tasks() -> List[Task]:
    _ensure_data_dir()
    if not TASKS_FILE.exists():
        return []
    raw = json.loads(TASKS_FILE.read_text(encoding="utf-8") or "{}")
    if isinstance(raw, dict) and "tasks" in raw:
        return ExtractedTasks.model_validate(raw).tasks
    # backward compat: plain list
    return [Task.model_validate(t) for t in raw]


def save_tasks(tasks: List[Task]) -> None:
    _ensure_data_dir()
    payload = ExtractedTasks(tasks=tasks).model_dump(mode="json")
    TASKS_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_plan() -> Optional[Plan]:
    _ensure_data_dir()
    if not PLAN_FILE.exists():
        return None
    raw = json.loads(PLAN_FILE.read_text(encoding="utf-8") or "{}")
    if not raw:
        return None
    return Plan.model_validate(raw)


def save_plan(plan: Plan) -> None:
    _ensure_data_dir()
    PLAN_FILE.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
