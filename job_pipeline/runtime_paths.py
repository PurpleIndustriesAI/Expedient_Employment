"""Astra public package resource and local runtime custody. Exact model unknown."""
from __future__ import annotations
import os
import sys
from pathlib import Path
from importlib.resources import files

RESOURCE_NAMES = frozenset({"access_policy.json", "agent_web_browser.json", "application_profile.example.json", "benefits_profile.example.json", "job_schema.json", "profile.example.json", "searches.example.json", "sample_jobs.json", "sample_profile.json", "demo_resume.txt"})

def source_root() -> Path:
    return Path(__file__).resolve().parent.parent

def checkout_root() -> Path | None:
    source = source_root()
    return source if (source / "pyproject.toml").is_file() and (source / "config" / "profile.example.json").is_file() else None

def workspace_root() -> Path:
    """Installed CLI never writes into site-packages; source checkout stays compatible."""
    explicit = os.environ.get("EXPEDIENT_WORKSPACE_ROOT")
    checkout = checkout_root()
    if explicit:
        target = Path(explicit).expanduser()
        if not target.is_absolute():
            raise ValueError("EXPEDIENT_WORKSPACE_ROOT must be absolute.")
    elif checkout is not None:
        return checkout
    elif sys.platform == "win32":
        target = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "Expedient Employment"
    elif sys.platform == "darwin":
        target = Path.home() / "Library" / "Application Support" / "Expedient Employment"
    else:
        target = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / "expedient-employment"
    target = target.resolve()
    if checkout is None and (target == source_root() or source_root() in target.parents):
        raise ValueError("Runtime workspace cannot be inside installed application source.")
    return target

def resource_path(name: str) -> Path:
    """Only shipped immutable named resources, not user-supplied path components."""
    if name not in RESOURCE_NAMES:
        raise ValueError("Unknown immutable resource.")
    entry = files("job_pipeline").joinpath("resources", name)
    path = Path(str(entry))
    if not path.is_file():
        raise FileNotFoundError(f"Packaged resource missing: {name}")
    return path
