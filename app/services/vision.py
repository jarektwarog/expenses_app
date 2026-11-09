import datetime
import time
import cv2
from typing import List
from google import genai
from google.genai import types
import numpy as np
from app.config import settings
from app.schemas import ReceiptResponse
import logging
from paddleocr import PaddleOCR

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Inicjalizacja klienta Gemini
client = genai.Client(api_key=settings.AI_API_KEY)

# Inicjalizacja PaddleOCR
ocr_engine = PaddleOCR(
    lang="pl",
    use_angle_cls=False,
    enable_mkldnn=False,
    cpu_threads=6,
)

import asyncio

async def extract_text_from_image(image_bytes: bytes, mime_type: str) -> str:
    return await asyncio.to_thread(
        extract_text_sync,
        image_bytes
    )


def resize_image(image, max_width=1024):
    height, width = image.shape[:2]

    if width <= max_width:
        return image

    scale = max_width / width

    new_size = (
        max_width,
        int(height * scale)
    )

    return cv2.resize(
        image,
        new_size,
        interpolation=cv2.INTER_AREA
    )


def extract_text_sync(image_bytes: bytes) -> str:
    nparr = np.frombuffer(image_bytes, np.uint8)
    gray_img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)

    if gray_img is None:
        return ""
    image_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image_np is None:
        logger.error("Nie udało się zdekodować obrazka!")
        return ""

    image_np = resize_image(image_np)
    result = ocr_engine.ocr(image_np)

    extracted_text = ""

    if result and len(result) > 0:
        doc = result[0]

        if isinstance(doc, dict):
            texts = doc.get("rec_texts", doc.get("rec_text", []))
            extracted_text = "\n".join(texts)
        else:
            for line in doc:
                if len(line) > 1 and line[1]:
                    extracted_text += line[1][0] + "\n"

    return extracted_text


async def categorize_receipt_text(raw_text: str, categories: List[str]) -> ReceiptResponse:
    """
    KROK 2: Analiza i kategoryzacja wyciągniętego tekstu przez LLM.
    """
    categories_str = ", ".join(categories)

    prompt = (
        "Przeanalizuj poniższy surowy tekst odczytany z paragonu. Wyodrębnij nazwę sklepu, łączną kwotę "
        "oraz absolutnie wszystkie pozycje wraz z cenami (po rabatach). Zanim zwrócisz wynik w formacie JSON, "
        "upewnij się matematycznie, że suma cen poszczególnych pozycji równa się całkowitej sumie paragonu. "
        f"Każdą pozycję przypisz do dokładnie jednej z kategorii: [{categories_str}].\n\n"
        "--- TEKST Z PARAGONU ---\n"
        f"{raw_text}\n"
        "------------------------"
    )

    response = await client.aio.models.generate_content(
        model=settings.AI_MODEL,
        contents=[prompt],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ReceiptResponse,
            temperature=0,
        ),
    )

    parsed_receipt = ReceiptResponse.model_validate_json(response.text)
    parsed_receipt.date = datetime.date.today().strftime("%Y-%m-%d")

    return parsed_receipt


async def process_receipt_pipeline(
    image_bytes: bytes,
    mime_type: str,
    categories: List[str]
) -> ReceiptResponse:

    start = time.perf_counter()

    raw_text = await extract_text_from_image(
        image_bytes,
        mime_type
    )

    ocr_time = time.perf_counter()

    parsed_receipt = await categorize_receipt_text(
        raw_text,
        categories
    )

    end = time.perf_counter()

    logger.info(
        "OCR: %.2fs | Gemini: %.2fs | TOTAL: %.2fs",
        ocr_time - start,
        end - ocr_time,
        end - start
    )

    return parsed_receipt
