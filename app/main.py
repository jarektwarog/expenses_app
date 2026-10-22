from fastapi import FastAPI
from app.routers import receipts
from app.database import engine, Base

Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Receipt OCR & Categorization Service",
    version="1.0.0",
    description="Serwis do ekstrakcji i kategoryzacji wydatków z paragonów."
)

app.include_router(receipts.router)

@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}
