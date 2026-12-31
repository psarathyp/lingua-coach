"""Speech to text with OpenAI's transcription API.

The learner's recording is sent as it is. The prompt asks for a word-for-word
transcript, mistakes included: for language practice, a transcript that quietly
fixes the grammar would hide exactly what the learner needs to hear about.
"""

from openai import OpenAIError

from app.config import OPENAI_TRANSCRIBE_MODEL
from app.llm import client

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB is several minutes of compressed speech

# Short hints in the learner's language work best as transcription prompts.
FAITHFUL_PROMPTS = {
    "fr": "Transcription mot à mot d'un apprenant de français. Garder ses erreurs de grammaire, "
          "ses hésitations et ses répétitions, sans rien corriger.",
}
DEFAULT_PROMPT = (
    "Word-for-word transcript of a language learner. Keep their grammar mistakes, "
    "hesitations and repetitions; don't correct anything."
)


def transcribe(audio: bytes, filename: str, content_type: str, language_code: str) -> str:
    try:
        result = client.audio.transcriptions.create(
            model=OPENAI_TRANSCRIBE_MODEL,
            file=(filename, audio, content_type),
            language=language_code,
            prompt=FAITHFUL_PROMPTS.get(language_code, DEFAULT_PROMPT),
        )
    except OpenAIError as err:
        raise RuntimeError(f"Transcription failed: {err}") from err
    return result.text.strip()
