import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openpyxl import Workbook, load_workbook

from services import excel_service
from services.detection_service import detect_batch
from services.excel_service import WorkbookValidationError, process_excel_file

CASES = [
    ("Pioneer Tower Partners - (SUPPRIMER)", "POSITIVE"),
    ("EXCLUIR Alpine Voyager Systems", "POSITIVE"),
    ("Prairie Voyager Group - SLETTES", "POSITIVE"),
    ("Löschen Prairie Lantern Logistics", "POSITIVE"),
    ("Delete old records", "POSITIVE"),
    ("Summit Delta Properties - Ikke SLETTES", "NEGATIVE"),
    ("NE PAS SUPPRIMER Willow Compass Foods", "NEGATIVE"),
    ("NICHT Löschen Ivory Garden Services", "NEGATIVE"),
    ("Acme - não apagar", "NEGATIVE"),
    ("Do not delete", "NEGATIVE"),
    ("Meridian Stone Foundation", "NEGATIVE"),
    # Negation must work wherever it sits in the name.
    ("ikke slettes Summit Delta Properties", "NEGATIVE"),
    ("Summit Delta Properties - ikke slettes", "NEGATIVE"),
    ("IKKE SLETTES Pioneer Tower Partners Group Ltd", "NEGATIVE"),
    ("no borrar Summit Delta Properties", "NEGATIVE"),
    ("Summit Delta Properties NO BORRAR", "NEGATIVE"),
    ("nao excluir Summit Delta Properties", "NEGATIVE"),
    ("NAO EXCLUIR Summit Delta Properties", "NEGATIVE"),
    ("não excluir Summit Delta Properties", "NEGATIVE"),
    ("NE PAS SUPPRIMER Summit Delta Properties", "NEGATIVE"),
    ("Summit ne pas supprimer Delta Properties", "NEGATIVE"),
]


class TestDetection(unittest.TestCase):

    def test_cases(self):
        results = detect_batch([text for text, _ in CASES])
        for (text, expected), result in zip(CASES, results):
            with self.subTest(text=text):
                self.assertEqual(result["classification"], expected)


def build_workbook(rows, header=("Review Notes", " Engagement_Name ")):
    wb = Workbook()
    ws = wb.active
    ws.append(list(header))
    for row in rows:
        ws.append(row)
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


class TestExcel(unittest.TestCase):

    ROWS = [
        ["DELETE in file name", "Summit Delta Properties - Ikke SLETTES"],
        ["Possible test file", "Pioneer Tower Partners - (SUPPRIMER)"],
        ["DELETE", "Meridian Stone Foundation"],
        ["x", "EXCLUIR Alpine Voyager Systems"],
    ]

    @staticmethod
    def names(sheet):
        return [r[1] for r in sheet.iter_rows(min_row=2, values_only=True)]

    def test_exports_summary_and_preservation(self):
        result = process_excel_file(build_workbook(self.ROWS))

        self.assertEqual(result["summary"], {
            "total_rows": 4, "delete": 2, "do_not_delete": 2,
        })

        delete = load_workbook(BytesIO(result["exports"]["delete"]))
        keep = load_workbook(BytesIO(result["exports"]["do_not_delete"]))
        self.assertEqual(delete.sheetnames, ["All Rows", "Delete Only"])
        self.assertEqual(keep.sheetnames, ["All Rows", "Do Not Delete Only"])

        for book in (delete, keep):
            sheet = book["All Rows"]
            highlighted = [
                sheet.cell(row=r, column=2).fill.patternType == "solid"
                for r in range(2, 6)
            ]
            self.assertEqual(highlighted, [False, True, False, True])
            for r, row in enumerate(self.ROWS, start=2):
                self.assertEqual(sheet.cell(row=r, column=1).value, row[0])
                self.assertEqual(sheet.cell(row=r, column=2).value, row[1])

        self.assertEqual(
            self.names(delete["Delete Only"]),
            ["Pioneer Tower Partners - (SUPPRIMER)",
             "EXCLUIR Alpine Voyager Systems"],
        )
        self.assertEqual(
            self.names(keep["Do Not Delete Only"]),
            ["Summit Delta Properties - Ikke SLETTES",
             "Meridian Stone Foundation"],
        )
        self.assertEqual(
            delete["Delete Only"]["A1"].value, "Review Notes"
        )

        # Only "All Rows" is highlighted; filtered sheets are plain.
        for sheet in (delete["Delete Only"], keep["Do Not Delete Only"]):
            for row in sheet.iter_rows():
                for cell in row:
                    self.assertIsNone(cell.fill.patternType)

    def test_only_engagement_name_reaches_detector(self):
        seen = []

        def spy(names):
            seen.extend(names)
            return [
                {"classification": "NEGATIVE", "keyword": None,
                 "matched_text": None, "method": None, "score": 0.0}
                for _ in names
            ]

        with mock.patch.object(excel_service, "detect_batch", spy):
            process_excel_file(build_workbook(self.ROWS))

        self.assertEqual(set(seen), {row[1] for row in self.ROWS})

    def test_missing_column_is_rejected(self):
        with self.assertRaises(WorkbookValidationError):
            process_excel_file(build_workbook([["a"]], header=("Notes",)))


if __name__ == "__main__":
    unittest.main()
