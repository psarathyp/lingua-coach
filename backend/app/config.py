"""Settings read from environment variables (and backend/.env when running outside Docker)."""

import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///lingua.db")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
LEARNER_NAME = os.getenv("LEARNER_NAME", "Learner")
OPENAI_TRANSCRIBE_MODEL = os.getenv("OPENAI_TRANSCRIBE_MODEL", "gpt-4o-mini-transcribe")





