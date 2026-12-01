import csv
import io
import json
import unittest

from docx import Document
from openpyxl import Workbook

from services.upload_parser import MAX_COURSE_ROWS, parse_course_upload


class CourseUploadParserTests(unittest.TestCase):
    def test_parses_csv_with_course_and_institute_columns(self):
        content = b"Course name,Institute offering\nAlgorithms,IIT Madras\n"

        self.assertEqual(
            parse_course_upload("courses.csv", content),
            [{"name": "Algorithms", "institute": "IIT Madras"}],
        )

    def test_parses_tab_delimited_text(self):
        content = "Course name\tInstitute offering\nNetworks\tIIT Bombay\n".encode()

        self.assertEqual(
            parse_course_upload("courses.txt", content),
            [{"name": "Networks", "institute": "IIT Bombay"}],
        )

    def test_parses_json_course_objects(self):
        content = json.dumps({
            "courses": [{
                "course_name": "Databases",
                "institute_offering": "IIT Kharagpur",
            }]
        }).encode()

        self.assertEqual(
            parse_course_upload("courses.json", content),
            [{"name": "Databases", "institute": "IIT Kharagpur"}],
        )

    def test_parses_json_array_with_header_row(self):
        content = json.dumps([
            ["Course title", "Institution offering"],
            ["Operating Systems", "IIT Hyderabad"],
        ]).encode()

        self.assertEqual(
            parse_course_upload("courses.json", content),
            [{"name": "Operating Systems", "institute": "IIT Hyderabad"}],
        )

    def test_parses_xlsx_active_sheet(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["Course name", "Institute offering"])
        sheet.append(["Machine Learning", "IIT Delhi"])
        content = io.BytesIO()
        workbook.save(content)

        self.assertEqual(
            parse_course_upload("courses.xlsx", content.getvalue()),
            [{"name": "Machine Learning", "institute": "IIT Delhi"}],
        )

    def test_parses_docx_table(self):
        document = Document()
        table = document.add_table(rows=1, cols=2)
        table.rows[0].cells[0].text = "Course name"
        table.rows[0].cells[1].text = "Institute offering"
        cells = table.add_row().cells
        cells[0].text = "Operating Systems"
        cells[1].text = "IIT Hyderabad"
        content = io.BytesIO()
        document.save(content)

        self.assertEqual(
            parse_course_upload("courses.docx", content.getvalue()),
            [{"name": "Operating Systems", "institute": "IIT Hyderabad"}],
        )

    def test_rejects_missing_column_headers(self):
        with self.assertRaisesRegex(ValueError, "Course name and Institute offering"):
            parse_course_upload("courses.csv", b"Name,School\nAlgorithms,IIT\n")

    def test_rejects_invalid_json_and_non_object_rows(self):
        with self.assertRaisesRegex(ValueError, "valid UTF-8 JSON"):
            parse_course_upload("courses.json", b"{bad json")

        with self.assertRaisesRegex(ValueError, "Each JSON course entry"):
            parse_course_upload("courses.json", b'{"courses": ["Algorithms"]}')

    def test_rejects_fields_longer_than_database_column_limit(self):
        content = (
            "Course name,Institute offering\n"
            f"{'A' * 256},IIT\n"
        ).encode()

        with self.assertRaisesRegex(ValueError, "255 characters or fewer"):
            parse_course_upload("courses.csv", content)

    def test_rejects_unsupported_legacy_word_format(self):
        with self.assertRaisesRegex(ValueError, "Supported file types"):
            parse_course_upload("courses.doc", b"legacy document")

    def test_enforces_course_row_limit(self):
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Course name", "Institute offering"])
        for index in range(MAX_COURSE_ROWS + 1):
            writer.writerow([f"Course {index}", "IIT"])

        with self.assertRaisesRegex(ValueError, "no more than 100 courses"):
            parse_course_upload("courses.csv", output.getvalue().encode())

    def test_rejects_files_over_size_limit(self):
        with self.assertRaisesRegex(ValueError, "5 MB or smaller"):
            parse_course_upload("courses.csv", b"x" * (5 * 1024 * 1024 + 1))


if __name__ == "__main__":
    unittest.main()
