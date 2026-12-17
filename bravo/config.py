"""Settings, read from the environment and an optional .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROLES = (
    "director", "architect", "researcher", "engineer",
    "experimental", "critic", "operator", "memory",
)


def load_dotenv(path: Path) -> None:
    """Minimal .env loader: KEY=VALUE lines; real environment variables win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")
        key = key.strip()
        if key and value and key not in os.environ:
            os.environ[key] = value


@dataclass
class Settings:
    home: Path
    model: str = "claude-opus-5-5"
    role_models: dict[str, str] = field(default_factory=dict)
    effort: str = "high"
    fallbacks: str = "default"
    max_usd_per_objective: float = 5.0
    max_agent_turns: int = 12
    web: bool = True
    sandbox: str = "auto"
    sandbox_image: str = "bravo-sandbox:latest"

    @property
    def db_path(self) -> Path:
        return self.home / "bravo.db"

    @property
    def workspace(self) -> Path:
        return self.home / "workspace"

    @property
    def reports(self) -> Path:
        return self.home / "reports"

    def model_for(self, role: str) -> str:
        return self.role_models.get(role, self.model)

    @classmethod
    def from_env(cls, env_file: Path | None = Path(".env")) -> "Settings":
        if env_file is not None:
            load_dotenv(env_file)
        e = os.environ
        role_models = {
            r: e[f"BRAVO_MODEL_{r.upper()}"] for r in ROLES if e.get(f"BRAVO_MODEL_{r.upper()}")
        }
        s = cls(
            home=Path(e.get("BRAVO_HOME", "./data")).resolve(),
            model=e.get("BRAVO_MODEL", "claude-opus-5-5"),
            role_models=role_models,
            effort=e.get("BRAVO_EFFORT", "high"),
            fallbacks=e.get("BRAVO_FALLBACKS", "default"),
            max_usd_per_objective=float(e.get("BRAVO_MAX_USD_PER_OBJECTIVE", "5")),
            max_agent_turns=int(e.get("BRAVO_MAX_AGENT_TURNS", "12")),
            web=e.get("BRAVO_WEB", "on").lower() not in ("off", "0", "false", "no"),
            sandbox=e.get("BRAVO_SANDBOX", "auto"),
            sandbox_image=e.get("BRAVO_SANDBOX_IMAGE", "bravo-sandbox:latest"),
        )
        s.ensure_dirs()
        return s

    def ensure_dirs(self) -> None:
        for d in (self.home, self.workspace, self.reports):
            d.mkdir(parents=True, exist_ok=True)
