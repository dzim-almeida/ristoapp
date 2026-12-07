"""The routes of the dashboard: one per section, admin only, each failing alone (dashboard decision 37)."""

from fastapi import APIRouter

from src.modules.dashboard.dependencies import admin_dependency

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"], dependencies=[admin_dependency])
