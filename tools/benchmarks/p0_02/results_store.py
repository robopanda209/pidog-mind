"""Unique, incremental, non-overwriting result storage for P0-02."""

from __future__ import annotations

import json
import os
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from version import TOOL_NAME, TOOL_VERSION


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def git_commit(repo_root: Path | None = None) -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    if result.returncode != 0:
        return "unknown"
    return (result.stdout or "").strip() or "unknown"


def new_run_id() -> str:
    return f"{utc_now()}-{uuid.uuid4().hex[:8]}"


class ResultStore:
    def __init__(
        self,
        root: Path,
        run_id: str | None = None,
        config: dict[str, Any] | None = None,
        commit: str | None = None,
    ) -> None:
        self.root = root
        self.run_id = run_id or new_run_id()
        self.run_dir = self.root / self.run_id
        if self.run_dir.exists():
            raise FileExistsError(f"Refusing to overwrite existing run directory: {self.run_dir}")
        self.run_dir.mkdir(parents=True, exist_ok=False)
        self.config = config or {}
        self.commit = commit if commit is not None else git_commit()
        self.completed: list[str] = []
        self._terminal_status: str | None = None
        self._reason: str | None = None
        self.write_manifest(status="running")

    def scenario_path(self, scenario: str, repeat: int) -> Path:
        return self.run_dir / f"{scenario}-r{repeat}.json"

    def write_json(self, path: Path, payload: dict[str, Any]) -> None:
        if path.exists():
            raise FileExistsError(f"Refusing to overwrite existing result: {path}")
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, path)

    def save_scenario(self, result: dict[str, Any]) -> Path:
        path = self.scenario_path(str(result["scenario"]), int(result["repeat"]))
        envelope = {
            "run_id": self.run_id,
            "utc": datetime.now(timezone.utc).isoformat(),
            "tool_name": TOOL_NAME,
            "tool_version": TOOL_VERSION,
            "commit": self.commit,
            "configuration": self.config,
            "result": result,
        }
        self.write_json(path, envelope)
        self.completed.append(path.name)
        self.write_manifest(status="running")
        return path

    def write_manifest(self, status: str, extra: dict[str, Any] | None = None) -> Path:
        terminal = {"completed", "partial", "failed", "aborted", "interrupted"}
        if extra and extra.get("reason"):
            self._reason = str(extra["reason"])
        if self._terminal_status is not None and status != self._terminal_status:
            status = self._terminal_status
        elif status in terminal:
            self._terminal_status = status
        path = self.run_dir / "manifest.json"
        payload = {
            "run_id": self.run_id,
            "utc": datetime.now(timezone.utc).isoformat(),
            "tool_name": TOOL_NAME,
            "tool_version": TOOL_VERSION,
            "commit": self.commit,
            "configuration": self.config,
            "status": status,
            "completed_files": list(self.completed),
        }
        if extra:
            payload.update(extra)
        if self._reason:
            payload["reason"] = self._reason
        payload["status"] = status
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, path)
        return path
