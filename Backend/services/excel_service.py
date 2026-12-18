import time
from io import BytesIO

from openpyxl import load_workbook
from copy import copy

from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter
from openpyxl.styles import PatternFill

from config import DETECTION_COLUMN
from services.detection_service import NEGATIVE, POSITIVE, detect_batch

YELLOW_FILL = PatternFill(fill_type="solid", fgColor="FFFFFF00")
NO_FILL = PatternFill(fill_type=None)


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


def _copy_rows(source, target, row_numbers):
    """Copy the header plus the given rows (values and styles) to target."""
    for new_row, old_row in enumerate([1, *row_numbers], start=1):
        for cell in source[old_row]:
            if isinstance(cell, MergedCell):
                continue
            new = target.cell(row=new_row, column=cell.column, value=cell.value)
            if cell.has_style:
                new._style = copy(cell._style)
            # Highlighting belongs to the "All Rows" sheet only.
            new.fill = NO_FILL
        height = source.row_dimensions[old_row].height
        if height:
            target.row_dimensions[new_row].height = height

    for letter, dimension in source.column_dimensions.items():
        target.column_dimensions[letter].width = dimension.width

    target.freeze_panes = source.freeze_panes


def _sheet_title(prefix, label, multi):
    title = f"{prefix} - {label}" if multi else label
    return title[:31]


def _build_export(base_bytes, classified, filtered_label, wanted):
    """Workbook with, per data sheet, an "All Rows" sheet (highlighted) and
    a filtered sheet holding only rows classified as ``wanted``."""
    workbook = load_workbook(BytesIO(base_bytes))
    multi = len(classified) > 1

    for title, rows in classified.items():
        sheet = workbook[title]
        selected = [r for r, label in rows.items() if label == wanted]

        filtered = workbook.create_sheet(
            _sheet_title(title, filtered_label, multi),
            index=workbook.index(sheet) + 1,
        )
        _copy_rows(sheet, filtered, selected)
        sheet.title = _sheet_title(title, "All Rows", multi)

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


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
    classified = {}  # sheet title -> {row number: classification}

    for worksheet, entries in sheets:
        classified[worksheet.title] = {}

        for row_number, name in entries:
            result = detections[name]
            is_positive = result["classification"] == POSITIVE

            classified[worksheet.title][row_number] = result["classification"]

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

    base = BytesIO()
    workbook.save(base)
    base_bytes = base.getvalue()

    exports = {
        "delete": _build_export(
            base_bytes, classified, "Delete Only", POSITIVE
        ),
        "do_not_delete": _build_export(
            base_bytes, classified, "Do Not Delete Only", NEGATIVE
        ),
    }

    total = len(rows)
    print(
        f"Excel processed: {total} rows ({len(unique_names)} unique), "
        f"{positive} positive in {time.perf_counter() - started:.2f}s"
    )

    return {
        "exports": exports,
        "summary": {
            "total_rows": total,
            "delete": positive,
            "do_not_delete": total - positive,
        },
        "rows": rows,
    }
