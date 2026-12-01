# NPTEL Course Comparison
Live Demo — [NPTELens](https://nptelens.onrender.com)

A Flask application for finding NPTEL courses, comparing published course statistics, and reviewing an estimate called the **Course Fit Index**. The app is a decision-support tool; its score is based on historical course statistics and does not predict an individual learner's outcome.

## Features

- Search courses by title or institute and add courses to a comparison.
- Compare course statistics with bar charts or key performance-rate line charts.
- Keep selected courses in the current browser's `localStorage`.
- Remove individual selections or clear the full selected-course list.
- Add multiple courses from an editable upload preview or manual two-column entry.
- Track bulk imports with live progress, match counts, and failure updates.
- Match bulk entries by exact course title and institute (case-insensitive).

## Requirements

- Python 3.11 or newer.
- Internet access when loading a new course catalog or retrieving NPTEL statistics.
- A modern browser with JavaScript enabled. Plotly is loaded from its public CDN.

## Local setup

Create and activate a virtual environment, then install the application dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate it with:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the application:

```bash
python app.py
```

On first start, the app creates its local database and loads the NPTEL course catalog. Open <http://127.0.0.1:5000>.

The database URL defaults to `sqlite:///courses.db`, stored in Flask's `instance/` directory. Set `DATABASE_URL` to use another SQLAlchemy-supported database. For example:

```bash
export DATABASE_URL="sqlite:///courses.db"
```

To initialize the database/catalog separately (for example, before starting a WSGI server), run:

```bash
flask --app app init-catalog
```

Catalog initialization only downloads course records when the database is empty. It does not refresh an existing catalog automatically.

## Production deployment

Do not expose Flask's built-in development server. On a Linux host, install dependencies, configure a persistent database, initialize the catalog, and run Gunicorn:

```bash
export FLASK_DEBUG=0
export DATABASE_URL="sqlite:///courses.db"
flask --app app init-catalog
gunicorn --workers 2 --bind 0.0.0.0:8000 app:app
```

Keep the SQLite instance directory on persistent storage, or configure a managed SQLAlchemy-compatible database and install its database driver. Put the application behind a TLS-terminating reverse proxy. Apply request-rate limits to public deployments, especially for `/parse_upload` and `/look_up/<course_id>`. Do not enable Flask debug mode in production.

## Bulk course files

Accepted formats are `.xlsx`, `.csv`, `.txt`, `.json`, and `.docx`.

- Maximum file size: 5 MiB.
- Maximum number of course rows: 100.
- Course and institute fields are limited to 255 characters.
- CSV/TXT/XLSX input needs a header row. Common header names include `Course name`/`Course` and `Institute offering`/`Institute`.
- DOCX input needs a table containing course and institute columns.
- JSON accepts an array of course objects, a `courses` array, or a two-dimensional array whose first row contains headers.
- Legacy `.doc` and `.xls` files are not supported.

Example JSON:

```json
{
  "courses": [
    {
      "course_name": "Algorithms",
      "institute_offering": "IIT Madras"
    }
  ]
}
```

Uploads are parsed in memory and are not saved to disk. Review and correct the preview before importing. Only exact title-and-institute matches are added; unmatched entries remain available in the preview with an error message.

## API overview

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Render the course search and comparison page. |
| `GET` | `/suggest?q=<text>` | Return up to 10 matching courses; queries shorter than two characters return an empty list. |
| `POST` | `/parse_upload` | Parse a multipart upload with the field name `file`. |
| `GET` | `/match_course?title=<title>&institute=<institute>` | Find an exact case-insensitive title-and-institute match. |
| `GET` | `/look_up/<course_id>` | Return NPTEL statistics and derived comparison values for a course. |
| CLI | `flask --app app init-catalog` | Create the database and initialize an empty catalog. |

API validation failures return JSON error messages. Statistics unavailable from NPTEL return HTTP 502; missing courses return HTTP 404. If the catalog is empty, course matching returns HTTP 503 with instructions to run `flask --app app init-catalog`.

## Tests

Run the automated unit and API tests:

```bash
python -m unittest discover -s tests -v
```

The suite uses an in-memory SQLite database and mocked NPTEL responses; it does not require network access. The same test suite runs in GitHub Actions on Python 3.11, 3.12, and 3.13. See [TESTING.md](TESTING.md) for cases and a manual release smoke checklist.

## Data, privacy, and limitations

- Course catalog and statistics are retrieved from NPTEL endpoints and may change or become unavailable.
- Course selections and statistics are stored in browser `localStorage`; they are not synchronized between browsers.
- Course files are processed by the server in memory and are not retained.
- The Course Fit Index reflects chosen parameters and weights. It is contextual, not an official NPTEL rating or universal ranking.
- See [Credits](credits.md), [License](license.md), and [Security](SECURITY.md).
