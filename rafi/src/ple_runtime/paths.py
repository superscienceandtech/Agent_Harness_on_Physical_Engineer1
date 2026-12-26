"""Workspace boundary: block path traversal, absolute paths and symlink escape."""

from __future__ import annotations

from pathlib import Path


class PathDenied(Exception):
    """Requested path is outside the allowed workspace."""


def safe_resolve(workspace: Path, rel: str) -> Path:
    if Path(rel).is_absolute():
        raise PathDenied("absolute paths are not allowed")
    root = workspace.resolve()
    try:
        candidate = (root / rel).resolve()  # resolve() follows symlinks
    except (ValueError, OSError) as exc:  # e.g. NUL byte in path
        raise PathDenied(f"invalid path: {rel!r}") from exc
    if candidate != root and root not in candidate.parents:
        raise PathDenied(f"path escapes workspace: {rel!r}")
    return candidate
