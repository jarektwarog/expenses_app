import datetime
from typing import List
from google import genai
from google.genai import types
from app.config import settings
from app.schemas import ReceiptResponse

# Inicjalizacja klienta Gemini
client = genai.Client(api_key=settings.AI_API_KEY)


async def parse_and_categorize_photo(
        image_bytes: bytes,
        mime_type: str,
        categories: List[str]
) -> ReceiptResponse:
    categories_str = ", ".join(categories)

    prompt = (
        "Przeanalizuj dołączone zdjęcie paragonu. Wyodrębnij nazwę sklepu, łączną kwotę "
        "oraz absolutnie wszystkie pozycje wraz z cenami (po rabatach). Zanim zwrócisz wynik w formacie JSON, "
        "upewnij się matematycznie, że suma cen poszczególnych pozycji równa się całkowitej sumie paragonu. "
        f"Każdą pozycję przypisz do dokładnie jednej z kategorii: [{categories_str}]."
    )

    response = client.models.generate_content(
        model=settings.AI_MODEL,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ReceiptResponse,
            temperature=0.1,
        ),
    )

    # walidacja danych zwróconych przez Gemini
    parsed_receipt = ReceiptResponse.model_validate_json(response.text)

    # nadpisanie daty dzisiejszą, ignorując to, co znalazło AI
    parsed_receipt.date = datetime.date.today().strftime("%Y-%m-%d")

    return parsed_receipt
