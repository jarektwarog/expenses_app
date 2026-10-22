import datetime
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from app.schemas import ReceiptResponse, ExpenseItem, CategoryCreate
from app.services.vision import parse_and_categorize_photo
from app.services.sound import parse_and_categorize_sound
from app import models
from app.database import get_db
from app.models import DBExpense, DBCategory

router = APIRouter(prefix="/receipts", tags=["Receipts"])

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_SOUND_TYPES = [
    "audio/wav",
    "audio/wave",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/m4a",
    "audio/mp4",
    "audio/aac",
]
DEFAULT_CATEGORIES = ["Spożywcze", "Alkohol", "Kosmetyki i Chemia", "Przyjemności", "Edukacja", "Dom", "Transport",
                      "Abonamenty", "Medycyna", "Ubranie i obuwie", "Kultura", "Inne"]

@router.post(
    "/analyze_photo",
    response_model=ReceiptResponse,
    status_code=status.HTTP_200_OK,
    summary="Analiza i kategoryzacja paragonu",
    description="Przyjmuje zdjęcie paragonu oraz listę kategorii rozdzieloną przecinkami."
)
async def analyze_photo(
    file: UploadFile = File(..., description="Zdjęcie paragonu (JPG, PNG, WEBP)"),
    categories: Optional[str] = Form(
        None,
        description="Kategorie rozdzielone przecinkiem, np. 'Jedzenie, Paliwo, Chemia'"
    )
):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Nieobsługiwany format pliku. Dopuszczalne: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )

    if categories:
        category_list = [c.strip() for c in categories.split(",") if c.strip()]
        if not category_list:
            category_list = DEFAULT_CATEGORIES
    else:
        category_list = DEFAULT_CATEGORIES

    try:
        content = await file.read()
        result = await parse_and_categorize_photo(
            image_bytes=content,
            mime_type=file.content_type,
            categories=category_list
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Błąd przetwarzania obrazu przez model: {str(e)}"
        )

##########################

@router.post(
    "/analyze_voice",
    response_model=ReceiptResponse,
    status_code=status.HTTP_200_OK,
    summary="Analiza wydatku (kategoria + kwota) na podstawie głosu",
    description="Przyjmuje nagranie (kategoria + kwota) oraz opcjonalną listę kategorii rozdzieloną przecinkami."
)
async def analyze_voice(
    file: UploadFile = File(..., description="Nagranie głosu (WAV, MPEG)"),
    categories: Optional[str] = Form(
        None,
        description="Kategorie rozdzielone przecinkiem, np. 'Jedzenie, Paliwo, Chemia'"
    )
):
    if file.content_type not in ALLOWED_SOUND_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Nieobsługiwany format pliku. Dopuszczalne: {', '.join(ALLOWED_SOUND_TYPES)}"
        )

    # Przetwarzanie listy kategorii
    if categories:
        category_list = [c.strip() for c in categories.split(",") if c.strip()]
        if not category_list:
            category_list = DEFAULT_CATEGORIES
    else:
        category_list = DEFAULT_CATEGORIES

    try:
        content = await file.read()
        result = await parse_and_categorize_sound(
            audio_bytes=content,
            categories=category_list
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Błąd przetwarzania głosu przez model: {str(e)}"
        )


@router.post("/save")
def save_expenses(expenses: List[ExpenseItem], db: Session = Depends(get_db)):
    db_items_to_save = []

    for expense in expenses:
        # Konwersja daty ze stringa "YYYY-MM-DD" na obiekt datetime.date
        try:
            parsed_date = expense.date
        except ValueError:
            # today as default
            parsed_date = datetime.date.today()

        # Utworzenie rekordu
        db_item = models.DBExpense(
            date=parsed_date,
            category=expense.category,
            amount=expense.amount
        )
        db.add(db_item)
        db_items_to_save.append(db_item)

    # Zrzut całego bloku danych (wszystkich wydatków z paragonu) do bazy
    db.commit()

    return {"status": "ok", "saved_count": len(db_items_to_save)}


@router.get("/debug-expenses", tags=["Debug"])
def print_expenses_to_logs(db: Session = Depends(get_db)):
    # Wykonanie zapytania do bazy
    wszystkie_wydatki = db.query(DBExpense).all()

    # Wypisanie wyników
    print("\n" + "=" * 40)
    print(" ZAPISANE REKORDY W BAZIE DANYCH:")
    print("=" * 40)

    if not wszystkie_wydatki:
        print(" Tabela jest pusta!")
    else:
        for wydatek in wszystkie_wydatki:
            print(f" ID: {wydatek.id} | Data: {wydatek.date} | Kategoria: {wydatek.category} | Kwota: {wydatek.amount}")

    print("=" * 40 + "\n")

    return {"status": "Zakończono. Sprawdź logi w terminalu Dockera!"}


@router.get("/categories")
def get_categories(db: Session = Depends(get_db)):
    kategorie_z_bazy = db.query(DBCategory).all()

    return [
        {"id": kategoria.id, "name": kategoria.name}
        for kategoria in kategorie_z_bazy
    ]


@router.post("/categories")
def save_category(category_in: CategoryCreate, db: Session = Depends(get_db)):
    # nowy obiekt modelu bazy danych
    nowa_kategoria = DBCategory(name=category_in.name)

    try:
        # dodanie do sesji i zapis w Postgresie
        db.add(nowa_kategoria)
        db.commit()

        # odświeżenie obiektu, aby pobrać wygenerowane przez bazę ID
        db.refresh(nowa_kategoria)

        # zwracanie utworzonego obiektu
        return {"id": nowa_kategoria.id, "name": nowa_kategoria.name}

    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Kategoria o podanej nazwie już istnieje.")


@router.delete("/categories/{cat_id}")
def delete_category(cat_id: int, db: Session = Depends(get_db)):
    # szukanie kategorii o podanym ID w bazie danych
    kategoria_do_usuniecia = db.query(DBCategory).filter(DBCategory.id == cat_id).first()

    if not kategoria_do_usuniecia:
        raise HTTPException(status_code=404, detail="Kategoria o podanym ID nie istnieje.")

    # usunięcie obiektu z sesji i zatwierdzenie zmiany (commit)
    db.delete(kategoria_do_usuniecia)
    db.commit()

    return {"message": "Kategoria została pomyślnie usunięta", "id": cat_id}


@router.get("/expenses", response_model=List[ExpenseItem])
def get_all_expenses(db: Session = Depends(get_db)):
    try:
        expenses = db.query(DBExpense).all()
        return expenses
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Błąd bazy danych: {str(e)}")
