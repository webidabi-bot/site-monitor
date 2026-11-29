# v0.1 review

Local checking application with a separate hosted sample-data demo. This document records the v0.1 review scope.

Try loading a JSON site list, editing thresholds, running a check, searching/filtering results, and downloading the report. Try invalid JSON and duplicate IDs; the previous list or report should remain available. Refresh should return to the example without starting any network checks.

The monitoring core was separated from its original deployment-specific orchestration. The standalone version uses Python's standard HTTP client, explicit redirect results, configurable thresholds, and a browser dashboard. It has no Git operations, cron tasks, service configuration, system identities, private site inventory, or deployment permissions.

Deliberate limits: manual single-run checks, no authentication, browser storage, history, alerting, scheduling, report re-import, or remote hosting. A local Python service is required because browser-only checks are restricted by cross-origin rules.

## Verified locally

Seven automated test groups passed: input validation and immutability, JSON boundaries, HTTP status handling and redirect preservation, slow/timeout/connection errors, threshold boundaries, report ordering/serialization, and dashboard API behavior. API checks include cross-origin rejection and source-file access rejection.

Browser checks passed for file loading, manual checks of five fixture response types, safe rendering of HTML-like names, combined search/status filters, downloaded report contents, invalid-list/report retention, mobile document width, and refresh without automatic probing. A blocked inline favicon found during review was corrected. Expected HTTP 400 responses during invalid-input testing are shown as inline errors.
