# Site Monitor

A local, manual HTTP site checker with a browser dashboard. Load a JSON site list, run checks, filter the results, and download a report. No accounts, Git automation, scheduler, database, or external Python dependencies.

**v0.1 clean release candidate. Not published; a distribution license must be selected before publication.**

## Run

Requires Python 3.10 or newer.

```sh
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

Reports include schema version, recorded time, thresholds, and per-site URL, status, HTTP code, timing, redirect location, and error. Unknown HTTP code and timing are null after a network failure. A redirect or a restricted endpoint is not automatically evidence that the underlying service is broken.

## Privacy

Your chosen list is sent only to the Python service on this computer, which requests the listed URLs. Those destination servers see requests from this computer. No external telemetry or cloud service is used. Site lists and reports remain in memory unless you explicitly download a report. Input files are never rewritten. Reports may contain your URLs and network error messages; review them before sharing.

This is a local tool, not a public checking API. Only the static dashboard files and example are served; local source files are not exposed by the server.

## Test

```sh
python3 -m unittest discover -s tests -v
```

Tests use local HTTP fixtures for healthy, slow, redirected, failed, and timed-out responses, plus validation and dashboard API checks. They do not contact public sites.
