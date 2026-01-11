#Author: Alaa Karzoun
#Date: 1/10/2026

from __future__ import annotations

import json
import os
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from google import genai

from .models import ExtractedTasks, Plan, PlanBlock, PlanDay, Task, Stress

# Load .env from project root (same folder as requirements.txt)
load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")


def _clean_json(text: str) -> str:
    # Remove ```json fences if present
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _gemini_json(prompt: str) -> Dict[str, Any]:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set. Put it in .env and restart the server.")

    client = genai.Client(api_key=GEMINI_API_KEY)
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
    )
    text = getattr(resp, "text", None) or ""
    text = _clean_json(text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find a JSON object in the output
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not m:
            raise
        return json.loads(m.group(0))


def extract_tasks(syllabus_text: str) -> ExtractedTasks:
    """
    Extracts tasks from raw syllabus text.
    Output schema:
    { "tasks": [ { "id": "...", "title": "...", "course": "...", "due_date": "YYYY-MM-DD"|null,
                  "estimated_minutes": 120, "priority": "low|medium|high", "status":"todo",
                  "notes": "..."|null } ] }
    """
    today = date.today().isoformat()
    prompt = f"""
You are extracting assignments from a course syllabus.

Return ONLY valid JSON (no markdown). Use this exact schema:
{{
  "tasks": [
    {{
      "id": "t1",
      "title": "short task title",
      "course": "optional course name or code",
      "due_date": "YYYY-MM-DD or null",
      "estimated_minutes": 60,
      "priority": "low|medium|high",
      "status": "todo",
      "notes": "optional extra context or null"
    }}
  ]
}}

Rules:
- If a due date is unclear, set due_date to null.
- estimated_minutes should be a reasonable guess (30-300).
- priority: high if it's an exam/major project, medium otherwise.
- status must start as "todo".
- Today is {today}.

Syllabus text:
\"\"\"{syllabus_text}\"\"\"
""".strip()

    data = _gemini_json(prompt)
    extracted = ExtractedTasks.model_validate(data)

    # Normalize IDs: replace t1/t2... with stable unique IDs
    # (we keep title/course/dates etc)
    from uuid import uuid4
    tasks = []
    for t in extracted.tasks:
        tasks.append(t.model_copy(update={"id": uuid4().hex}))
    return ExtractedTasks(tasks=tasks)


def generate_plan(
    tasks: List[Task],
    hours_per_day: float,
    block_minutes: int,
    stress_level: Stress,
    behind: bool = False,
) -> Plan:
    """
    Simple planner:
    - schedules only TODO tasks
    - allocates work from start_date to each task's due_date (or in order if missing)
    - "behind" mode: starts today and prioritizes overdue tasks first
    """
    start = date.today()
    remaining = [t for t in tasks if t.status != "done"]
    warnings: List[str] = []

    # Sort: overdue first if behind, else due date then priority
    def sort_key(t: Task):
        due = t.due_date or date.max
        pr = {"high": 0, "medium": 1, "low": 2}[t.priority]
        overdue = 0
        if t.due_date and t.due_date < start:
            overdue = -1
        return (overdue if behind else 0, due, pr, t.title.lower())

    remaining.sort(key=sort_key)

    daily_capacity = int(hours_per_day * 60)
    if stress_level == "high":
        daily_capacity = max(30, int(daily_capacity * 0.7))
        warnings.append("You’re doing okay. High-stress mode is on, so the plan is lighter to avoid overload.")
    elif stress_level == "low":
        daily_capacity = int(daily_capacity * 1.1)

    # allocate for up to 60 days by default
    days: List[PlanDay] = []
    day_cursor = start
    max_days = 60

    # make a queue of (task, minutes_left)
    queue = [(t, max(5, int(t.estimated_minutes))) for t in remaining]

    for _ in range(max_days):
        if not queue:
            break
        capacity = daily_capacity
        blocks: List[PlanBlock] = []

        # Fill today's capacity
        while queue and capacity > 0:
            t, mins_left = queue[0]
            chunk = min(block_minutes, mins_left, capacity)
            if chunk <= 0:
                break
            blocks.append(PlanBlock(task_id=t.id, title=t.title, minutes=chunk))
            mins_left -= chunk
            capacity -= chunk
            if mins_left <= 0:
                queue.pop(0)
            else:
                queue[0] = (t, mins_left)

        day_total = daily_capacity - capacity
        days.append(PlanDay(day=day_cursor, blocks=blocks, total_minutes=day_total))
        day_cursor += timedelta(days=1)

    if queue:
        warnings.append(
            "You’re doing okay. There isn’t enough time in the next 60 days to schedule everything as estimated — "
            "try increasing hours/day a little, splitting big tasks, or lowering time estimates."
        )

    # Warn about overdue tasks
    overdue_titles = [t.title for t in remaining if t.due_date and t.due_date < start]
    if overdue_titles:
        shown = ", ".join(overdue_titles[:5])
        more = "…" if len(overdue_titles) > 5 else ""
        warnings.append(f"You’re doing okay. Past-due tasks: {shown}{more} (the plan will focus on these first).")

    return Plan(
        generated_on=date.today(),
        start_date=start,
        hours_per_day=hours_per_day,
        block_minutes=block_minutes,
        stress_level=stress_level,
        behind=behind,
        days=days,
        warnings=warnings,
    )
