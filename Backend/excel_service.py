from io import BytesIO
from itertools import zip_longest
from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.styles import Font
from config import DETECTION_COLUMN, REVIEW_NOTES_COLUMN, REVIEW_NOTES_FILTER
from detection import detect_batch

DELETE, KEEP = "Delete", "Do Not Delete"


class WorkbookValidationError(ValueError):
    pass


def _find_column(sheet, name=DETECTION_COLUMN):
    target = name.strip().replace("_", " ").casefold()
    for cell in next(sheet.iter_rows(min_row=1, max_row=1), []):
        if (
            isinstance(cell.value, str)
            and cell.value.strip().replace("_", " ").casefold() == target
        ):
            return cell.column


def _build_export(rows):
    """One workbook, one sheet, two columns: Delete | Do Not Delete."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Results"
    sheet.append([DELETE, KEEP])

    for column in (sheet["A1"], sheet["B1"]):
        column.font = Font(bold=True)

    names = lambda label: [r["engagement_name"] for r in rows if r["classification"] == label]
    for delete, keep in zip_longest(names(DELETE), names(KEEP)):
        sheet.append([delete, keep])

    sheet.column_dimensions["A"].width = sheet.column_dimensions["B"].width = 60
    sheet.freeze_panes = "A2"

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def process_excel_file(file_content: bytes):
    try:
        workbook = load_workbook(BytesIO(file_content))
    except Exception as error:
        raise WorkbookValidationError("The file is not a valid .xlsx workbook.") from error

    # Only engagement_name (and the Review Notes gate) are ever read.
    entries = []  # (sheet title, row number, engagement_name, check?)
    review_target = REVIEW_NOTES_FILTER.strip().casefold()
    found_column = False

    for sheet in workbook.worksheets:
        column = _find_column(sheet, DETECTION_COLUMN)
        if column is None:
            continue
        found_column = True
        review_column = _find_column(sheet, REVIEW_NOTES_COLUMN)

        for row in sheet.iter_rows(min_row=2):
            if len(row) < column:
                continue
            cell = row[column - 1]
            if (
                isinstance(cell, MergedCell)
                or cell.data_type == "f"
                or not isinstance(cell.value, str)
                or not cell.value.strip()
            ):
                continue
            check = True  # without a Review Notes column every row is checked
            if review_column is not None:
                note = row[review_column - 1].value if len(row) >= review_column else None
                check = isinstance(note, str) and review_target in note.casefold()
            entries.append((sheet.title, cell.row, cell.value.strip(), check))

    if not found_column:
        raise WorkbookValidationError(
            f"No worksheet has a '{DETECTION_COLUMN}' column in its first row."
        )

    names = list(dict.fromkeys(name for _, _, name, check in entries if check))
    is_delete = dict(zip(names, detect_batch(names))) if names else {}

    rows = [
        {
            "sheet": title,
            "row": row_number,
            "engagement_name": name,
            "classification": DELETE if check and is_delete[name] else KEEP,
        }
        for title, row_number, name, check in entries
    ]
    deletes = sum(row["classification"] == DELETE for row in rows)

    return {
        "export": _build_export(rows),
        "summary": {
            "total_rows": len(rows),
            "delete": deletes,
            "do_not_delete": len(rows) - deletes,
        },
        "rows": rows,
    }
