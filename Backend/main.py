
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from config import FRONTEND_URL
from detectors.negation_detector import negation_detector
from services.detection_service import KEYWORDS  # loads dictionary once
from services.embedding_service import get_embedding_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    embedding_service = get_embedding_service()
    embedding_service.load_model()
    embedding_service.get_keyword_embeddings(KEYWORDS)
    negation_detector.load_model()
    yield


app = FastAPI(
    title="Excel Keyword Detection",
    description=(
        "Upload Excel files, detect engagement keywords "
        "and highlight matching cells."
    ),
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(
    router,
    prefix="/api",
    tags=["Excel Processing"]
)


@app.get("/")
def root():
    return {
        "message": "Excel Keyword Detection API is running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


