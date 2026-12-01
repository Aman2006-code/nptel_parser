# Repository guide for coding agents

## Project shape

- `app.py` defines the Flask application, JSON endpoints, and the `init-catalog` CLI command.
- `models.py` contains the SQLAlchemy `Course` model and shared database extension.
- `services/utils.py` retrieves the NPTEL catalog/statistics and computes course metrics.
- `services/upload_parser.py` validates and parses supported bulk course files.
- `templates/index.html`, `static/style.css`, and `static/app.js` implement the browser UI.
- `tests/` contains standard-library `unittest` parser and API tests.

## Working agreements

- Read existing code and tests before changing behavior; keep changes focused.
- Keep uploaded data in memory, retain the 5 MiB upload cap, 100-course limit, and 255-character field limit unless the product requirement explicitly changes them.
- Application import creates the schema and loads the catalog from NPTEL only when the database is empty. Automated tests must use an in-memory database and mock the catalog fetch before importing `app`.
- Preserve existing course records; catalog initialization must not replace a populated database.
- Preserve JSON error responses and meaningful HTTP status codes for API failures.
- Keep generated databases, local secrets, and virtual environments out of version control.
- Update README/API documentation and tests when changing routes, upload formats, limits, or score calculations.
- Do not commit credentials, local database files, uploaded course lists, or personal data.

## Validation

Run the focused automated suite after Python changes:

```bash
python -m unittest discover -s tests -v
```

For frontend changes, also run:

```bash
node --check static/app.js
git diff --check
```

The app's automated tests use an in-memory SQLite database. Do not point tests at a developer or production database.
