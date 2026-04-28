"""Runtime context shared across SDK runs and local tools."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SessionFile:
    """Metadata for a file attached to the current session."""

    name: str
    path: str

    @property
    def resolved_path(self) -> Path:
        return Path(self.path).expanduser().resolve()


@dataclass
class AgentRuntimeContext:
    """Context object passed into `Runner.run(..., context=...)`."""

    session_id: str
    agent_id: str
    workspace_root: Path
    uploads_root: Path
    outputs_root: Path
    request_context: dict[str, Any] = field(default_factory=dict)
    session_files: list[SessionFile] = field(default_factory=list)
    generated_files: list[str] = field(default_factory=list)

    def allowed_roots(self) -> tuple[Path, ...]:
        return (
            self.workspace_root.expanduser().resolve(),
            self.uploads_root.expanduser().resolve(),
            self.outputs_root.expanduser().resolve(),
        )

    def is_path_allowed(self, path: Path) -> bool:
        resolved = path.expanduser().resolve()
        return any(
            resolved == root or root in resolved.parents
            for root in self.allowed_roots()
        )

    def resolve_user_path(self, raw_path: str) -> Path:
        candidate = Path(raw_path).expanduser()
        if not candidate.is_absolute():
            candidate = self.workspace_root / candidate
        resolved = candidate.resolve()
        if not self.is_path_allowed(resolved):
            raise PermissionError(f"Path is outside allowed roots: {raw_path}")
        return resolved

    def find_session_file(self, file_ref: str) -> SessionFile | None:
        normalized = file_ref.strip()
        for file in self.session_files:
            if file.path == normalized or file.name == normalized:
                return file
            if Path(file.path).name == normalized:
                return file
        return None

    def add_generated_file(self, file_path: str | Path) -> None:
        path = Path(file_path).expanduser().resolve()
        if not self.is_path_allowed(path):
            raise PermissionError(f"Generated file is outside allowed roots: {file_path}")
        if path.is_file():
            value = str(path)
            if value not in self.generated_files:
                self.generated_files.append(value)
