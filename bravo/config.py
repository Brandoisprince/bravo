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
    env_path: Path | None = None

    @property
    def db_path(self) -> Path:
        return self.home / "bravo.db"

    @property
    def workspace(self) -> Path:
        return self.home / "workspace"

    @property
    def reports(self) -> Path:
        return self.home / "reports"

    @property
    def documents(self) -> Path:
        return self.home / "Documents"  # money docs the owner can open/print: estimates, invoices…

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
        s.env_path = env_file.resolve() if env_file is not None else None
        s.ensure_dirs()
        return s

    def ensure_dirs(self) -> None:
        for d in (self.home, self.workspace, self.reports):
            d.mkdir(parents=True, exist_ok=True)


def has_credentials() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))


def set_env_value(env_path: Path, name: str, value: str) -> None:
    """Write NAME=value into .env (creating or replacing the line) and apply it now."""
    from . import vault
    if vault.set_secret(name, value):  # encryption on: secrets go to the vault, never .env
        if env_path.exists():
            vault._strip_env(env_path, (name,))
        return
    lines = env_path.read_text(encoding="utf-8-sig").splitlines() if env_path.exists() else []
    out, done = [], False
    for line in lines:
        if line.strip().startswith(f"{name}="):
            if not done:
                out.append(f"{name}={value}")
                done = True
        else:
            out.append(line)
    if not done:
        out.insert(0, f"{name}={value}")
    env_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    os.environ[name] = value


def save_api_key(env_path: Path, key: str) -> None:
    set_env_value(env_path, "ANTHROPIC_API_KEY", key)


# Windows: child programs started from the windowless BRAVO would each pop up a black
# console window for a moment. Pass **NO_WINDOW to subprocess calls to prevent that.
NO_WINDOW: dict = {"creationflags": 0x08000000} if os.name == "nt" else {}
