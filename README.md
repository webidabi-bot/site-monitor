# Site Monitor

A local, manual HTTP site checker with a browser dashboard. Load a JSON site list, run checks, filter the results, and download a report. No accounts, Git automation, scheduler, database, or external Python dependencies.

[![MIT license](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Version](https://img.shields.io/badge/version-0.1.0-brightgreen.svg)](https://github.com/webidabi-bot/site-monitor/releases/tag/v0.1.0)

**[Try the browser demo (sample data)](https://webidabi-bot.github.io/site-monitor/)** · [Download v0.1.0](https://github.com/webidabi-bot/site-monitor/releases/tag/v0.1.0) · [Report an issue](https://github.com/webidabi-bot/site-monitor/issues)

![Site Monitor showing local test results](docs/screenshots/overview.png)

A focused tool for checking a small set of websites from your own computer. Nothing runs automatically: you choose the targets, start the check, and decide whether to save the results.

## Browser demo

**[Try Site Monitor in your browser](https://webidabi-bot.github.io/site-monitor/)**

Explore the dashboard with clearly labeled fictional results: statuses, search, filters, and JSON report downloads. The hosted demo does not check websites or accept your own site lists. Downloaded demo reports include `demo: true`. For real HTTP checks and your own JSON files, run the local Python app below.

## Features

- **Local manual checks:** one HTTP GET per site, with up to eight sites checked concurrently. The hosted demo uses fixed fictional results.
- **Clear results:** healthy, slow, redirected, and failed responses shown with text and color.
- **Your configuration:** open a JSON list or edit it directly in the dashboard.
- **Adjustable thresholds:** choose the socket timeout and slow-response cutoff.
- **Useful details:** HTTP codes, response timings, redirect destinations, and network errors.
- **Focused views:** search names or URLs and filter results by status.
- **Portable reports:** download the latest completed run as formatted JSON.
- **Local operation:** no accounts, installation packages, database, telemetry, or cloud service.

## Quick start

Requires Python 3.10 or newer.

```sh
git clone https://github.com/webidabi-bot/site-monitor.git
cd site-monitor
python3 server.py
```

Open http://127.0.0.1:8100/. Use `--port 8101` to choose another port. The server binds only to loopback; it is intended for local use.

## Use

1. Load the bundled example or choose **Open JSON** for your own list.
2. Edit URLs and thresholds in the text area if needed.
3. Click **Run checks**. There are no automatic checks on page load or refresh.
4. Search by site name or URL, or filter by status. Summary counts describe the entire latest check, independent of filters.
5. Choose **Download report** for a JSON copy of the latest completed check.

Loading a list does not run it or erase the previous results. Invalid lists and failed checks retain the last report. Refreshing restores the example and clears the report. The example uses public example.com URLs; it does not contain private sites.

## Site list format

See [examples/sites.json](examples/sites.json).

```json
{
  "timeoutSeconds": 5,
  "slowMs": 800,
  "sites": [
    {"id": "example", "name": "Example website", "url": "https://example.com"}
  ]
}
```

- 1–50 sites, at most 256 KiB of JSON.
- Each site needs exactly `id`, `name`, and `url`.
- IDs are unique lowercase slugs, up to 63 characters. Names are nonempty text, up to 200 characters.
- URLs must be HTTP or HTTPS, up to 2,048 characters, with no credentials, whitespace, or fragment.
- Optional `timeoutSeconds`: 0.1–15, default 5. This is a socket-operation timeout, not a guaranteed overall deadline for DNS and all connection steps.
- Optional `slowMs`: 1–15,000, default 800.
- Unknown configuration fields are rejected. Full validation happens before any check starts.

## Results

| Status | Meaning |
| --- | --- |
| up | HTTP 2xx, response time at or below the slow threshold |
| slow | HTTP 2xx, response time above the slow threshold |
| redirect | HTTP 3xx; destination is displayed but never followed |
| down | HTTP 4xx/5xx, connection/TLS failure, timeout, or other unsuccessful status |

Checks use HTTP GET, with up to eight concurrent requests. Timing measures the elapsed wait through connection setup and response headers, not a full page load or precise browser performance metric. Response bodies are not stored. HTTPS uses normal certificate verification. Ambient proxy settings, cookies, and credentials are not used. Each site is checked once per run; no retries or uptime history are included.

Reports include schema version, recorded time, thresholds, and per-site URL, status, HTTP code, timing, redirect location, and error. The download describes the whole completed check, including sites hidden by filters. Unknown HTTP code and timing are null after a network failure. A redirect or a restricted endpoint is not automatically evidence that the underlying service is broken.

## Privacy

Your chosen list is sent only to the Python service on this computer, which requests the listed URLs. Those destination servers see requests from this computer. No external telemetry or cloud service is used. Site lists and reports remain in memory unless you explicitly download a report. Input files are never rewritten. Reports may contain your URLs and network error messages; review them before sharing.

This is a local tool, not a public checking API. Only the static dashboard files and example are served; local source files are not exposed by the server.

## Test

```sh
python3 -m unittest discover -s tests -v
```

Tests use local HTTP fixtures for healthy, slow, redirected, failed, and timed-out responses, plus validation and dashboard API checks. They do not contact public sites.

## Screenshots

Screenshots use local HTTP fixtures with fictional site labels. Their loopback URLs illustrate the app and are not public demo endpoints.

### Filtered results

![Status filter showing failed test sites](docs/screenshots/filtered.png)

### Mobile layout

<img src="docs/screenshots/mobile.png" alt="Site Monitor on a narrow screen" width="390">

## Report format

A report is a recorded observation. It is separate from the input list and cannot be reopened as a site list in v0.1.

```json
{
  "schema": 1,
  "checkedAt": "2026-11-28T12:00:00+00:00",
  "timeoutSeconds": 5,
  "slowMs": 800,
  "sites": [
    {
      "id": "example",
      "name": "Example website",
      "url": "https://example.com",
      "status": "up",
      "http": 200,
      "ms": 120,
      "checkedAt": "2026-11-28T12:00:00+00:00",
      "redirectTo": null,
      "error": null
    }
  ]
}
```

This record is illustrative; it is not a measured result for example.com.

## Troubleshooting and limits

- **Port already in use:** run `python3 server.py --port 8101`, then open the printed address.
- **Browser cannot connect:** keep the terminal running and use the exact localhost URL. Opening the HTML directly is unsupported.
- **Invalid site list:** check the field names, unique IDs, allowed URLs, thresholds, and file size above. JSON syntax is checked when opening a file; full site validation runs before requests start.
- **TLS or connection error:** check connectivity and the target certificate. The app keeps certificate verification enabled.
- **Redirect result:** the original URL answered with HTTP 3xx; the app does not test the destination.
- **401, 403, or 429:** authentication or rate limits may explain the result. Checks do not sign in or bypass restrictions.
- **Slow or timed-out run:** sites run concurrently in groups of up to eight. The timeout applies to socket operations; DNS and multiple connection steps can make the full run take longer.
- **Refreshing loses results:** there is no automatic persistence. Download the report before leaving.

The local server is required for HTTP checks. A static host such as GitHub Pages alone cannot perform equivalent checks because of browser cross-origin restrictions. v0.1 has no scheduling, alerts, historical uptime, authentication, retries, command-line check command, or public checking endpoint.

## Project structure

| Path | Purpose |
| --- | --- |
| `server.py` | Loopback dashboard server and manual-check endpoint |
| `monitor.py` | Input validation, HTTP probing, and reports |
| `static/` | Dashboard HTML, styling, and browser interactions |
| `examples/sites.json` | Public example site list |
| `tests/test_monitor.py` | Local HTTP fixtures and regression checks |

## Contributing

Report reproducible bugs through [GitHub issues](https://github.com/webidabi-bot/site-monitor/issues). Include fictional or redacted input, the observed result, and your Python version. Run the test suite before submitting a focused pull request. Never attach private site inventories or unreviewed reports.

## License

[MIT](LICENSE). Copyright 2026 Site Monitor contributors.

## Demo hosting

GitHub Pages publishes the static sample-data demo from `main` after tests pass. Build it locally with `python3 scripts/build_demo.py`; serve `dist/` with a static server to preview. The demo shares the dashboard renderer with the local app and reads only bundled fictional JSON. It does not expose a public probing service.
