#Author: Alaa Karzoun
#Date: 1/10/2026

from __future__ import annotations

from pathlib import Path
from uuid import uuid4
from datetime import date

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from .ai import extract_tasks, generate_plan
from .models import Task
from .storage import load_tasks, save_tasks, load_plan, save_plan

app = FastAPI()

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    tasks = load_tasks()
    plan = load_plan()
    return templates.TemplateResponse("index.html", {"request": request, "tasks": tasks, "plan": plan})


@app.post("/extract")
def extract(syllabus_text: str = Form(...)):
    extracted = extract_tasks(syllabus_text)
    save_tasks(extracted.tasks)
    return RedirectResponse(url="/tasks", status_code=303)


@app.get("/tasks", response_class=HTMLResponse)
def tasks_page(request: Request):
    tasks = load_tasks()
    return templates.TemplateResponse("tasks.html", {"request": request, "tasks": tasks})


@app.post("/tasks/add")
def add_task(
    title: str = Form(...),
    course: str = Form(""),
    due_date: str = Form(""),
    estimated_minutes: int = Form(60),
    priority: str = Form("medium"),
    notes: str = Form(""),
):
    tasks = load_tasks()
    dd = date.fromisoformat(due_date) if due_date else None
    tasks.append(
        Task(
            id=uuid4().hex,
            title=title.strip(),
            course=course.strip() or None,
            due_date=dd,
            estimated_minutes=estimated_minutes,
            priority=priority,  # type: ignore[arg-type]
            status="todo",
            notes=notes.strip() or None,
        )
    )
    save_tasks(tasks)
    return RedirectResponse(url="/tasks", status_code=303)


@app.post("/tasks/{task_id}/toggle")
def toggle_task(task_id: str):
    tasks = load_tasks()
    for t in tasks:
        if t.id == task_id:
            t.status = "done" if t.status != "done" else "todo"
            break
    save_tasks(tasks)
    return RedirectResponse(url="/tasks", status_code=303)


@app.post("/tasks/{task_id}/delete")
def delete_task(task_id: str):
    tasks = [t for t in load_tasks() if t.id != task_id]
    save_tasks(tasks)
    return RedirectResponse(url="/tasks", status_code=303)


@app.post("/tasks/{task_id}/update")
def update_task(
    task_id: str,
    title: str = Form(...),
    course: str = Form(""),
    due_date: str = Form(""),
    estimated_minutes: int = Form(60),
    priority: str = Form("medium"),
    status: str = Form("todo"),
    notes: str = Form(""),
):
    tasks = load_tasks()
    for t in tasks:
        if t.id == task_id:
            t.title = title.strip()
            t.course = course.strip() or None
            t.due_date = date.fromisoformat(due_date) if due_date else None
            t.estimated_minutes = int(estimated_minutes)
            t.priority = priority  # type: ignore[assignment]
            t.status = status  # type: ignore[assignment]
            t.notes = notes.strip() or None
            break
    save_tasks(tasks)
    return RedirectResponse(url="/tasks", status_code=303)


@app.get("/plan", response_class=HTMLResponse)
def plan_page(request: Request):
    tasks = load_tasks()
    plan = load_plan()
    return templates.TemplateResponse("plan.html", {"request": request, "tasks": tasks, "plan": plan})


@app.post("/plan/generate")
def plan_generate(
    hours_per_day: float = Form(1.0),
    block_minutes: int = Form(25),
    stress_level: str = Form("medium"),
):
    tasks = load_tasks()
    plan = generate_plan(tasks, hours_per_day, block_minutes, stress_level, behind=False)  # type: ignore[arg-type]
    save_plan(plan)
    return RedirectResponse(url="/plan", status_code=303)


@app.post("/plan/behind")
def plan_behind(
    hours_per_day: float = Form(1.0),
    block_minutes: int = Form(25),
    stress_level: str = Form("medium"),
):
    tasks = load_tasks()
    plan = generate_plan(tasks, hours_per_day, block_minutes, stress_level, behind=True)  # type: ignore[arg-type]
    save_plan(plan)
    return RedirectResponse(url="/plan", status_code=303)
