from openai import OpenAI

from app.config import OPENAI_MODEL

client = OpenAI()  # picks up OPENAI_API_KEY from the environment
MODEL = OPENAI_MODEL
