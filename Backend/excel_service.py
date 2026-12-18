from copy import copy
from io import BytesIO
from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.styles import PatternFill
from config import DETECTION_COLUMN
from detection import detect_batch

DELETE, KEEP = "Delete", "Do Not Delete"
YELLOW = PatternFill(fill_type="solid", fgColor="FFFFFF00")
NO_FILL = PatternFill(fill_type=None)


class WorkbookValidationError(ValueError):
    pass


def _find_column(sheet):
    for cell in next(sheet.iter_rows(min_row=1, max_row=1), []):
        if (
            isinstance(cell.value, str)
            and cell.value.strip().casefold() == DETECTION_COLUMN
        ):
            return cell.column


def _copy_rows(source, target, row_numbers):
    """Copy the header plus the given rows (values, styles, widths)."""
    for new_row, old_row in enumerate([1, *row_numbers], start=1):
        for cell in source[old_row]:
            if isinstance(cell, MergedCell):
                continue
            new = target.cell(row=new_row, column=cell.column, value=cell.value)
            if cell.has_style:
                new._style = copy(cell._style)
            new.fill = NO_FILL  # highlighting belongs to "All Rows" only
        if source.row_dimensions[old_row].height:
            target.row_dimensions[new_row].height = (
                source.row_dimensions[old_row].height
            )

    for letter, dimension in source.column_dimensions.items():
        target.column_dimensions[letter].width = dimension.width

    target.freeze_panes = source.freeze_panes


def _build_export(base_bytes, labels, wanted):
    """Per data sheet: "All Rows" (highlighted) plus a sheet of ``wanted`` rows."""
    workbook = load_workbook(BytesIO(base_bytes))
    multi = len(labels) > 1

    def title(sheet_title, suffix):
        return (f"{sheet_title} - {suffix}" if multi else suffix)[:31]

    for sheet_title, rows in labels.items():
        sheet = workbook[sheet_title]
        filtered = workbook.create_sheet(
            title(sheet_title, f"{wanted} Only"), index=workbook.index(sheet) + 1
        )
        _copy_rows(sheet, filtered, [r for r, label in rows.items() if label == wanted])
        sheet.title = title(sheet_title, "All Rows")

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def process_excel_file(file_content: bytes):
    try:
        workbook = load_workbook(BytesIO(file_content))
    except Exception as error:
        raise WorkbookValidationError("The file is not a valid .xlsx workbook.") from error

    # Isolation: only engagement_name strings are ever read for detection.
    sheets = []  # (worksheet, [(row number, engagement_name)])
    for sheet in workbook.worksheets:
        column = _find_column(sheet)
        if column is None:
            continue
        entries = [
            (row[column - 1].row, row[column - 1].value.strip())
            for row in sheet.iter_rows(min_row=2)
            if len(row) >= column
            and not isinstance(row[column - 1], MergedCell)
            and row[column - 1].data_type != "f"
            and isinstance(row[column - 1].value, str)
            and row[column - 1].value.strip()
        ]
        sheets.append((sheet, entries))

    if not sheets:
        raise WorkbookValidationError(
            f"No worksheet has a '{DETECTION_COLUMN}' column in its first row."
        )

    names = list(dict.fromkeys(n for _, entries in sheets for _, n in entries))
    is_delete = dict(zip(names, detect_batch(names)))

    labels, rows = {}, []
    for sheet, entries in sheets:
        labels[sheet.title] = {}
        for row_number, name in entries:
            label = DELETE if is_delete[name] else KEEP
            labels[sheet.title][row_number] = label
            rows.append({
                "sheet": sheet.title,
                "row": row_number,
                "engagement_name": name,
                "classification": label,
            })
            if label == DELETE:
                for cell in sheet[row_number]:
                    if not isinstance(cell, MergedCell):
                        cell.fill = YELLOW

    base = BytesIO()
    workbook.save(base)
    deletes = sum(row["classification"] == DELETE for row in rows)

    return {
        "exports": {
            "delete": _build_export(base.getvalue(), labels, DELETE),
            "do_not_delete": _build_export(base.getvalue(), labels, KEEP),
        },
        "summary": {
            "total_rows": len(rows),
            "delete": deletes,
            "do_not_delete": len(rows) - deletes,
        },
        "rows": rows,
    }
