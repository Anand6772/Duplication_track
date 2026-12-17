import time
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.styles import PatternFill

from config import DETECTION_COLUMN
from services.detection_service import POSITIVE, detect_batch

YELLOW_FILL = PatternFill(fill_type="solid", fgColor="FFFFFF00")


class WorkbookValidationError(ValueError):
    pass


def _find_column(worksheet):
    for cell in next(worksheet.iter_rows(min_row=1, max_row=1), []):
        if (
            isinstance(cell.value, str)
            and cell.value.strip().casefold() == DETECTION_COLUMN
        ):
            return cell.column
    return None


def process_excel_file(file_content: bytes):
    started = time.perf_counter()

    try:
        workbook = load_workbook(BytesIO(file_content), data_only=False)
    except Exception as error:
        raise WorkbookValidationError(
            "The file is not a valid .xlsx workbook."
        ) from error

    # Phase 1 - isolation: collect ONLY engagement_name strings. Nothing
    # else from the workbook is ever passed to the detection engine.
    sheets = []
    for worksheet in workbook.worksheets:
        column = _find_column(worksheet)
        if column is None:
            continue

        entries = []  # (row_number, engagement_name)
        for row in worksheet.iter_rows(min_row=2):
            cell = row[column - 1] if len(row) >= column else None
            if (
                cell is None
                or isinstance(cell, MergedCell)
                or cell.data_type == "f"
                or not isinstance(cell.value, str)
                or not cell.value.strip()
            ):
                continue
            entries.append((cell.row, cell.value.strip()))

        sheets.append((worksheet, entries))

    if not sheets:
        raise WorkbookValidationError(
            f"No worksheet has a '{DETECTION_COLUMN}' column in its first row."
        )

    # Phase 2 - detect over unique names only.
    unique_names = list(dict.fromkeys(
        name for _, entries in sheets for _, name in entries
    ))
    detections = dict(zip(unique_names, detect_batch(unique_names)))

    # Phase 3 - highlight POSITIVE rows, build preview rows.
    rows, positive = [], 0

    for worksheet, entries in sheets:
        for row_number, name in entries:
            result = detections[name]
            is_positive = result["classification"] == POSITIVE

            if is_positive:
                positive += 1
                for cell in worksheet[row_number]:
                    if not isinstance(cell, MergedCell):
                        cell.fill = YELLOW_FILL

            rows.append({
                "sheet": worksheet.title,
                "row": row_number,
                "engagement_name": name,
                "classification": result["classification"],
                "keyword": result["keyword"],
                "matched_text": result["matched_text"],
                "method": result["method"],
                "score": result["score"],
            })

    output = BytesIO()
    workbook.save(output)

    total = len(rows)
    print(
        f"Excel processed: {total} rows ({len(unique_names)} unique), "
        f"{positive} positive in {time.perf_counter() - started:.2f}s"
    )

    return {
        "file_content": output.getvalue(),
        "summary": {
            "total_rows": total,
            "positive_delete": positive,
            "negative_delete": total - positive,
        },
        "rows": rows,
    }
