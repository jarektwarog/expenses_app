import asyncio
import tempfile
from typing import List
from faster_whisper import WhisperModel
from google import genai
from google.genai import types
from app.config import settings
from app.schemas import ReceiptResponse

gemini_client = genai.Client(api_key=settings.AI_API_KEY)

whisper_model = WhisperModel("base", device="cpu", compute_type="int8")


def _transcribe_sync(audio_bytes: bytes, mime_type: str) -> str | None:
    suffix = {
        "audio/wav": ".wav",
        "audio/mpeg": ".mp3",
    }.get(mime_type, ".tmp")

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        # rozpakowanie wyniku na generator segmentów i informacje
        segments, info = whisper_model.transcribe(
            tmp_path,
            language="pl"
        )

        # iteracja po generatorze i złączenie tekstu w jedną całość
        text = "".join([segment.text for segment in segments])

        return text.strip()
    finally:
        import os
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

async def parse_and_categorize_sound(
    audio_bytes: bytes,
    categories: List[str] = None,
    mime_type: str = "audio/mpeg",
) -> ReceiptResponse:
    if categories is None:
        categories = []

    transcribed_text = await asyncio.to_thread(
        _transcribe_sync,
        audio_bytes,
        mime_type
    )

    categories_str = ", ".join(categories)
    prompt = (
        "Przeanalizuj poniższą transkrypcję notatki głosowej dotyczącej wydatków/paragonu:\n\n"
        f"\"\"\"{transcribed_text}\"\"\"\n\n"
        "Wyodrębnij podany produkt lub kategorię wraz z kwotą. "
        f"Pozycję przypisz do dokładnie jednej z kategorii: [{categories_str}]."
    )

    # instancja czatu
    chat = gemini_client.aio.chats.create(
        model=settings.AI_MODEL,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ReceiptResponse,
            temperature=0.1,
        )
    )

    # wysłanie promptu i oczekiwanie na odpowiedź
    response = await chat.send_message(prompt)

    return ReceiptResponse.model_validate_json(response.text)
