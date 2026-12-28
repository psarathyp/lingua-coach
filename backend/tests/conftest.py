"""Shared test setup. pytest runs this file before any test file."""

import os

# The OpenAI client is created when app.llm is imported, and it refuses to start
# without a key. Tests never call OpenAI (they use fake question writers), so a
# dummy key is enough. setdefault keeps a real key if one is already set.
os.environ.setdefault("OPENAI_API_KEY", "test-key-not-used")
