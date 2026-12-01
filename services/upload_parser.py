import csv
import io
import json
import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_COURSE_ROWS = 100
MAX_ARCHIVE_FILES = 1000
MAX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024

COURSE_HEADERS = {"course", "course name", "course title", "subject", "subject name"}
INSTITUTE_HEADERS = {
    "institute",
    "institute name",
    "institute offering",
    "institution",
    "institution name",
    "institution offering",
    "offered by",
}


class _MissingHeadersError(ValueError):
    pass


def _normalize_header(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def _clean_cell(value):
    return "" if value is None else str(value).strip()


def _column_indexes(headers):
    normalized = [_normalize_header(header) for header in headers]
    course_index = next(
        (index for index, value in enumerate(normalized) if value in COURSE_HEADERS),
        None,
    )
    institute_index = next(
        (index for index, value in enumerate(normalized) if value in INSTITUTE_HEADERS),
        None,
    )
    if course_index is None or institute_index is None:
        raise _MissingHeadersError(
            "Include columns named Course name and Institute offering."
        )
    return course_index, institute_index


def _parse_table(rows):
    iterator = iter(rows)
    headers = next(iterator, None)
    if headers is None:
        raise ValueError("The uploaded file contains no rows.")

    course_index, institute_index = _column_indexes(headers)
    courses = []
    for row in iterator:
        row = list(row)
        name = _clean_cell(row[course_index] if course_index < len(row) else None)
        institute = _clean_cell(
            row[institute_index] if institute_index < len(row) else None
        )
        if not name and not institute:
            continue
        if len(name) > 255 or len(institute) > 255:
            raise ValueError(
                "Course names and institutes must be 255 characters or fewer."
            )
        courses.append({"name": name, "institute": institute})
        if len(courses) > MAX_COURSE_ROWS:
            raise ValueError(f"Upload no more than {MAX_COURSE_ROWS} courses at a time.")

    if not courses:
        raise ValueError("The uploaded file contains no course rows.")
    return courses


def _validate_archive(content):
    try:
        with ZipFile(io.BytesIO(content)) as archive:
            files = archive.infolist()
    except BadZipFile as error:
        raise ValueError("The uploaded document is not a valid Office file.") from error

    expanded_size = sum(file.file_size for file in files)
    if len(files) > MAX_ARCHIVE_FILES or expanded_size > MAX_UNCOMPRESSED_BYTES:
        raise ValueError("The Office file expands beyond the supported size.")


def _parse_delimited_text(content):
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("Text files must use UTF-8 encoding.") from error

    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
    except csv.Error:
        dialect = csv.excel_tab if "\t" in sample else csv.excel
    return _parse_table(csv.reader(io.StringIO(text), dialect))


def _parse_json(content):
    try:
        payload = json.loads(content.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Upload a valid UTF-8 JSON file.") from error

    if isinstance(payload, dict) and isinstance(payload.get("courses"), list):
        payload = payload["courses"]

    if isinstance(payload, list) and payload and isinstance(payload[0], list):
        return _parse_table(payload)

    if isinstance(payload, dict):
        payload = [payload]
    if not isinstance(payload, list) or not payload:
        raise ValueError("JSON must contain a non-empty array of course objects.")

    courses = []
    for item in payload:
        if not isinstance(item, dict):
            raise ValueError("Each JSON course entry must be an object.")
        normalized = {_normalize_header(key): value for key, value in item.items()}
        name = next(
            (
                _clean_cell(normalized[key])
                for key in COURSE_HEADERS
                if key in normalized
            ),
            "",
        )
        institute = next(
            (
                _clean_cell(normalized[key])
                for key in INSTITUTE_HEADERS
                if key in normalized
            ),
            "",
        )
        if not name and not institute:
            continue
        if len(name) > 255 or len(institute) > 255:
            raise ValueError(
                "Course names and institutes must be 255 characters or fewer."
            )
        courses.append({"name": name, "institute": institute})
        if len(courses) > MAX_COURSE_ROWS:
            raise ValueError(f"Upload no more than {MAX_COURSE_ROWS} courses at a time.")

    if not courses:
        raise ValueError("The JSON file contains no course rows.")
    return courses


def _parse_xlsx(content):
    _validate_archive(content)
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except (BadZipFile, InvalidFileException, KeyError) as error:
        raise ValueError("Upload a valid .xlsx workbook.") from error

    try:
        return _parse_table(
            workbook.active.iter_rows(
                values_only=True,
                max_row=MAX_COURSE_ROWS + 2,
                max_col=64,
            )
        )
    finally:
        workbook.close()


def _parse_docx(content):
    _validate_archive(content)
    try:
        document = Document(io.BytesIO(content))
    except (BadZipFile, PackageNotFoundError, KeyError) as error:
        raise ValueError("Upload a valid .docx document.") from error

    for table in document.tables:
        rows = ([cell.text for cell in row.cells] for row in table.rows)
        try:
            return _parse_table(rows)
        except _MissingHeadersError:
            continue
    raise ValueError(
        "DOCX files must contain a table with Course name and Institute offering columns."
    )


def parse_course_upload(filename, content):
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("Files must be 5 MB or smaller.")

    extension = Path(filename or "").suffix.lower()
    if extension in {".csv", ".txt"}:
        return _parse_delimited_text(content)
    if extension == ".json":
        return _parse_json(content)
    if extension == ".xlsx":
        return _parse_xlsx(content)
    if extension == ".docx":
        return _parse_docx(content)
    raise ValueError("Supported file types are .xlsx, .csv, .docx, .txt, and .json.")
