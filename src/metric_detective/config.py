"""Environment-only configuration; never log secret fields."""
from dataclasses import dataclass, field
import os
from urllib.parse import urlparse
from dotenv import load_dotenv

def _bounded(value: str | None, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(value or default)))
    except (ValueError, TypeError):
        return default

@dataclass(frozen=True)
class Settings:
    provider: str = ""
    model: str = ""
    key: str = field(default="", repr=False)
    endpoint: str = ""
    max_agent_calls: int = 12
    max_tool_calls: int = 20
    max_retries: int = 1
    timeout: int = 90
    search: bool = False
    search_provider: str = ""
    search_key: str = field(default="", repr=False)

    @property
    def error(self):
        if not self.key or not self.model:
            return "Configure a model name and matching API key."
        if self.provider not in {"gemini", "anthropic", "openai-compatible"}:
            return "Choose gemini, anthropic or openai-compatible."
        if self.provider == "openai-compatible":
            u = urlparse(self.endpoint)
            if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment:
                return "Provide a trusted HTTPS OpenAI-compatible base URL (without credentials or query)."
        elif self.endpoint:
            return "Native providers use their official endpoint. Leave LLM_BASE_URL blank."
        if len(self.model) > 160 or any(c in self.model for c in "?#\\"):
            return "Invalid model name."
        return None

    @property
    def configured(self):
        return self.error is None

    @property
    def signature(self):
        import hashlib
        return hashlib.sha256((self.provider + "|" + self.model + "|" + self.endpoint + "|" + self.key).encode()).hexdigest()

def load_settings():
    load_dotenv()
    p = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    p = {"claude": "anthropic", "openai": "openai-compatible", "openai_compatible": "openai-compatible"}.get(p, p)
    key_name = {"gemini": "GOOGLE_API_KEY", "anthropic": "ANTHROPIC_API_KEY",
                "openai-compatible": "OPENAI_COMPATIBLE_API_KEY"}.get(p, "")
    return Settings(
        p, os.getenv("LLM_MODEL", "").strip(), os.getenv(key_name, "").strip(),
        os.getenv("LLM_BASE_URL", "").strip().rstrip("/"),
        _bounded(os.getenv("MAX_AGENT_CALLS"), 12, 1, 30),
        _bounded(os.getenv("MAX_TOOL_CALLS"), 20, 1, 50),
        _bounded(os.getenv("MAX_RETRIES"), 1, 0, 1),
        _bounded(os.getenv("RUN_TIMEOUT_SECONDS"), 90, 5, 180),
        os.getenv("ENABLE_LIVE_SEARCH", "false").lower() == "true",
        os.getenv("SEARCH_PROVIDER", "").strip().lower(), os.getenv("SEARCH_API_KEY", "").strip(),
    )
