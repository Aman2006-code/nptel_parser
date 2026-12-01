# Security policy

## Supported version

Security fixes are applied to the current default branch. Deployments should use a reviewed, up-to-date revision and current supported dependency versions.

## Reporting a vulnerability

Please report suspected vulnerabilities privately through GitHub's private vulnerability reporting for this repository, if it is enabled. If it is unavailable, contact the repository maintainer through a private GitHub channel before sharing technical details publicly. Do not include credentials, personal data, or sensitive course files in a report.

## Deployment notes

- Do not run with Flask debug mode enabled on a public interface.
- Use a production WSGI server behind HTTPS and keep the database on private, persistent storage.
- The upload endpoint enforces size, row-count, and field-length limits and parses files in memory. Public deployments should also apply request-rate limits at the reverse proxy.
- Browser course selections are stored in that browser's `localStorage`; avoid using a shared browser profile for private selections.
- The app has no user authentication or authorization. Do not treat it as a private data-management system.
