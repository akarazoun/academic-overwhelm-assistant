#Author: Alaa Karzoun
#Date: 1/10/2026

from __future__ import annotations

from datetime import date
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


Priority = Literal["low", "medium", "high"]
Status = Literal["todo", "done"]
Stress = Literal["low", "medium", "high"]


class Task(BaseModel):
    id: str
    title: str
    course: Optional[str] = None
    due_date: Optional[date] = None
    estimated_minutes: int = Field(default=60, ge=5, le=24 * 60)
    priority: Priority = "medium"
    status: Status = "todo"
    notes: Optional[str] = None


class ExtractedTasks(BaseModel):
    tasks: List[Task] = Field(default_factory=list)


class PlanBlock(BaseModel):
    task_id: str
    title: str
    minutes: int = Field(ge=1)


class PlanDay(BaseModel):
    day: date
    blocks: List[PlanBlock] = Field(default_factory=list)
    total_minutes: int = 0


class Plan(BaseModel):
    generated_on: date
    start_date: date
    hours_per_day: float = Field(ge=0.25, le=16)
    block_minutes: int = Field(ge=5, le=180)
    stress_level: Stress = "medium"
    behind: bool = False
    days: List[PlanDay] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
