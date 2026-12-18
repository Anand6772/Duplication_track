import base64
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from config import MAX_UPLOAD_SIZE_MB, PREVIEW_ROW_LIMIT
from schemas.detection_schema import DetectionRequest, DetectionResponse
from services.detection_service import detect_batch
from services.excel_service import WorkbookValidationError, process_excel_file

router = APIRouter()

XLSX_MIME = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


@router.post("/detect", response_model=DetectionResponse)
def detect(request: DetectionRequest):
    return detect_batch([request.engagement_name])[0]


@router.post("/excel/process")
async def process_excel(file: UploadFile = File(...)):

    if Path(file.filename or "").suffix.lower() != ".xlsx":
        raise HTTPException(400, "Only .xlsx files are supported.")

    limit = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = await file.read(limit + 1)

    if len(content) > limit:
        raise HTTPException(
            413, "Uploaded file exceeds the maximum allowed size."
        )
    if not content:
        raise HTTPException(400, "Uploaded file is empty.")

    try:
        result = await run_in_threadpool(process_excel_file, content)
    except WorkbookValidationError as error:
        raise HTTPException(400, str(error))
    except Exception as error:
        raise HTTPException(500, f"Excel processing failed: {error}")

    rows = result["rows"]

    stem = Path(file.filename).stem

    return {
        "summary": result["summary"],
        "preview": rows[:PREVIEW_ROW_LIMIT],
        "preview_truncated": len(rows) > PREVIEW_ROW_LIMIT,
        "mime_type": XLSX_MIME,
        "files": [
            {
                "label": label,
                "filename": f"{stem}_{suffix}.xlsx",
                "file_base64": base64.b64encode(
                    result["exports"][key]
                ).decode(),
            }
            for key, label, suffix in (
                ("delete", "Delete", "Delete"),
                ("do_not_delete", "Do Not Delete", "DoNotDelete"),
            )
        ],
    }
