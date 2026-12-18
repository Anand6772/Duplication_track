import base64
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from config import FRONTEND_URL, MAX_UPLOAD_SIZE_MB, PREVIEW_ROW_LIMIT
from detection import warm_up
from excel_service import WorkbookValidationError, process_excel_file


@asynccontextmanager
async def lifespan(app: FastAPI):
    warm_up()  # load models once at startup
    yield

app = FastAPI(title="Duplication Track", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/excel/process")
async def process_excel(file: UploadFile = File(...)):
    if Path(file.filename or "").suffix.lower() != ".xlsx":
        raise HTTPException(400, "Only .xlsx files are supported.")

    limit = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = await file.read(limit + 1)

    if len(content) > limit:
        raise HTTPException(413, "Uploaded file exceeds the maximum allowed size.")
    if not content:
        raise HTTPException(400, "Uploaded file is empty.")

    try:
        result = await run_in_threadpool(process_excel_file, content)
    except WorkbookValidationError as error:
        raise HTTPException(400, str(error))
    except Exception as error:
        raise HTTPException(500, f"Excel processing failed: {error}")

    stem = Path(file.filename).stem

    return {
        "summary": result["summary"],
        "preview": result["rows"][:PREVIEW_ROW_LIMIT],
        "preview_truncated": len(result["rows"]) > PREVIEW_ROW_LIMIT,
        "files": [
            {
                "label": label,
                "filename": f"{stem}_{suffix}.xlsx",
                "file_base64": base64.b64encode(result["exports"][key]).decode(),
            }
            for key, label, suffix in (
                ("delete", "Delete", "Delete"),
                ("do_not_delete", "Do Not Delete", "DoNotDelete"),
            )
        ],
    }
