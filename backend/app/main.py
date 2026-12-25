from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.convert_routes import router as convert_router
from app.routes.pdf_routes import router as pdf_router

app = FastAPI(title="PDFHub API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pdf_router)
app.include_router(convert_router)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "PDFHub API"}
