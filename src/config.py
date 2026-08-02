"""Application settings loaded from environment variables / .env."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"
DUCKDB_PATH = PROCESSED_DATA_DIR / "warehouse.duckdb"
MAX_CSV_UPLOAD_BYTES = int(os.getenv("MAX_CSV_UPLOAD_BYTES", str(1024**3)))
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "20"))
MAX_QUESTION_CHARS = int(os.getenv("MAX_QUESTION_CHARS", "4000"))
MAX_QUERY_ROWS = int(os.getenv("MAX_QUERY_ROWS", "200"))
MAX_RESULT_CHARS = int(os.getenv("MAX_RESULT_CHARS", "20000"))
MAX_AGENT_STEPS = int(os.getenv("MAX_AGENT_STEPS", "12"))


@dataclass(frozen=True)
class Settings:
    openai_api_key: str | None
    openai_model: str
    anthropic_api_key: str | None
    anthropic_model: str
    max_history_messages: int = MAX_HISTORY_MESSAGES
    max_question_chars: int = MAX_QUESTION_CHARS
    max_query_rows: int = MAX_QUERY_ROWS
    max_result_chars: int = MAX_RESULT_CHARS
    max_agent_steps: int = MAX_AGENT_STEPS


def get_settings() -> Settings:
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", ""),
    )
