"""Compatibility entry point for existing ``gunicorn main:app`` commands."""

from axe.api import app

__all__ = ["app"]
