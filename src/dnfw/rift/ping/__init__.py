"""Shim (ours): DN2-Rift dnfw.ping is ours unchanged (live.py the same bytes at 2fd901ac): RIFT imports our module."""
from ...ping import live

__all__ = ["live"]
