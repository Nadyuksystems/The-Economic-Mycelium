# Security Policy

## Scope & Local-First Boundary
Economic Mycelium is a local-first research application. By design:
* Provider API keys (`FRED_API_KEY`, `BLS_API_KEY`, `BEA_API_KEY`) are read **only** from local backend environment variables, never stored in the repository, never sent to the browser, and redacted from error messages.
* Standalone HTML scenario exports escape all dynamic user/event strings and JSON appendices to prevent script injection.
* Local plugins in `plugins/` execute arbitrary Python on your machine—only install plugins from sources you trust.

## Reporting a Vulnerability
Please do **not** open a public GitHub issue for security vulnerabilities (such as credential leakage, XSS in exported reports, or unsafe file/path handling). Instead, use GitHub's private Security Advisory reporting on this repository or contact the maintainer directly with reproduction steps.
