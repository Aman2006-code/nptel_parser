# Test plan and release checks

## Automated suite

Run from the repository root with Python 3.11 or newer:

```bash
python -m unittest discover -s tests -v
```

Tests use an in-memory SQLite database. NPTEL network responses are mocked, so test execution is deterministic and does not change the local course catalog.

| Test area | Automated coverage |
| --- | --- |
| File parsing | CSV, TSV, JSON objects and header arrays, XLSX, DOCX, supported headers, malformed input, unsupported extensions, empty data, row/file/field limits. |
| Search and matching | Short search terms, matching suggestions, exact title/institute matching, case-insensitive input, missing fields, and not-found results. |
| Upload API | Successful multipart upload, JSON validation errors, and oversized-request response. |
| Statistics API | Successful response, missing course, unavailable statistics, and invalid zero-registration data. |
| Catalog initialization | Initializes an empty database once and does not fetch again when the catalog already exists. |

GitHub Actions runs this suite on Python 3.11, 3.12, and 3.13 for pushes and pull requests.

## Manual release smoke tests

Run these checks against a staging deployment with a disposable browser profile and a test database. Do not use real student or account data.

| ID | Steps | Expected result |
| --- | --- | --- |
| UI-01 | Open the home page over HTTPS. | Page renders without server errors; search, selected-subject area, and chart panel are visible. |
| UI-02 | Search for a known course, select it, then select a second course. | Suggestions appear; each selected course appears once and the chart refreshes. |
| UI-03 | Remove a selected course, then reload the page. | The course is removed from the comparison and remains removed after reload in that browser. |
| UI-04 | Switch between Bar and Line. | Bar mode shows the statistic selector; line mode hides it and displays the key performance-rate series. |
| UP-01 | Upload a valid CSV/XLSX/DOCX/TXT/JSON course list. | Rows appear in an editable preview; the original upload is not written to disk. |
| UP-02 | Correct a course name or institute in the preview and submit. | Exact matches with available statistics are added; unmatched or unavailable rows remain identifiable with an error. |
| UP-03 | Submit a file with missing headers, malformed content, or an unsupported extension. | The page shows a readable validation error and remains usable. |
| UP-04 | Upload a file larger than 5 MiB or a list with more than 100 courses. | The request is rejected with a clear error; no partial import occurs. |
| API-01 | Request a known course's statistics, then request an unknown ID. | Known course returns JSON; unknown course returns 404 JSON. |
| API-02 | Simulate NPTEL being unavailable. | Statistics endpoint returns 502 JSON and does not return a success-shaped empty result. |
| OPS-01 | Restart the staging service and query the catalog. | Database persists and service starts without re-downloading an existing catalog. |
| OPS-02 | Inspect deployment configuration and logs. | Debug mode is off; database and environment files are not publicly served; no secrets or uploaded file contents appear in logs. |

## Before release

- Run the automated suite and review all test output.
- Confirm production uses Gunicorn or another production WSGI server behind HTTPS, not Flask's development server.
- Confirm `DATABASE_URL` points to persistent storage and the catalog was initialized with `flask --app app init-catalog`.
- Confirm the deployment has request limits/rate limits and can reach the NPTEL endpoints and Plotly CDN as required.
- Check the current diff for accidentally staged databases, uploads, environment files, or generated artifacts.
