"""Application settings loaded from environment variables / .env."""
from __future__ import annotations

import os
import logging
import sys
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
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()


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
    log_level: str = LOG_LEVEL


def get_settings() -> Settings:
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5.6-luna"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", ""),
    )


def configurar_logging(nivel: str | None = None) -> None:
    """Configura logs do projeto no stderr sem expor credenciais."""
    nome_nivel = (nivel or LOG_LEVEL).upper()
    valor_nivel = getattr(logging, nome_nivel, None)
    if not isinstance(valor_nivel, int):
        nome_nivel = "INFO"
        valor_nivel = logging.INFO

    logger_projeto = logging.getLogger("src")
    logger_projeto.setLevel(valor_nivel)
    logger_projeto.propagate = False
    handlers_codex = [
        handler for handler in logger_projeto.handlers
        if getattr(handler, "_segur_ai_handler", False)
    ]
    if handlers_codex:
        for handler in handlers_codex:
            handler.setLevel(valor_nivel)
        return

    handler = logging.StreamHandler(sys.stderr)
    handler._segur_ai_handler = True  # type: ignore[attr-defined]
    handler.setLevel(valor_nivel)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s — %(message)s"
    ))
    logger_projeto.addHandler(handler)
    logger_projeto.info("Logging da aplicação configurado com nível %s.", nome_nivel)
