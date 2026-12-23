"""Versioned API router aggregation."""

from fastapi import APIRouter

from app.api.routes import check_ins, dashboard, habit_logs, habits

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(habits.router)
api_router.include_router(habit_logs.router)
api_router.include_router(check_ins.router)
api_router.include_router(dashboard.router)
