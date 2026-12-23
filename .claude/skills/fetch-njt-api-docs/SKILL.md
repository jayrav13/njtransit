---
name: fetch-njt-api-docs
description: Pull NJ Transit's official developer API reference (BUSDATA, RailData, bus GTFS G2 and deprecated V1, rail GTFS-RT PDFs plus the matching Swagger/OpenAPI specs) into this repo, list what the specs define, and check the gem's form fields against them. Use when asked to fetch, download, refresh or diff the NJ Transit API docs or PDFs, to use or read the Swagger specs, to check the gem against the official reference, or when a doc link on developer.njtransit.com changes.
---

# NJ Transit API reference: fetch, browse, check

One script does everything: `.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py`. It uses only the Python 3.9+ standard library. Run it from the repo root.

| Command | What it does |
|---|---|
| `fetch_docs.py fetch` | Downloads the PDFs and specs |
| `fetch_docs.py endpoints [--spec RailData]` | Lists every endpoint and form field the specs define |
| `fetch_docs.py check [--strict]` | Compares the specs with `lib/njtransit/resources/*.rb` |

Nothing here needs a developer-portal sign-in, token or credentials.

## Where things go

| Path | Contents | In git? |
|---|---|---|
| `docs/api/reference/pdf/*.pdf` | NJ Transit's reference PDFs | **No.** `/docs/api/` is git-ignored ("not for distribution"). Never `git add -f` these |
| `docs/api/reference/text/*.txt` | `pdftotext -layout` copies of the PDFs, for grepping | No (ignored) |
| `docs/reference/njtransit/swagger/*.json` | Developer OpenAPI specs | Yes |
| `docs/reference/njtransit/portal/appDocumentation.js` | The portal's per-API metadata: PDF links, sample calls, token life, hidden deprecation notices | Yes |
| `docs/reference/njtransit/MANIFEST.tsv` | One row per file: name, bytes, sha256, source URL. Sorted, no timestamps | Yes |
| `docs/reference/njtransit/PORTAL_NOTES.md` | Signed-in vs. public portal notes and the gem gap analysis | Yes (hand-written) |

## 1. Pull the docs

```bash
cd "$(git rev-parse --show-toplevel)"
command -v pdftotext || brew install poppler     # optional: needed only for the text copies
.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py fetch
```

Each file prints `ok <path>`. A failure prints `FAIL <url>: <reason>`; the script keeps going and exits 1 at the end. `--pdf-dir` and `--ref-dir` change where things go.

What happens, in order:
1. It downloads `https://developer.njtransit.com/registration/appdocumentation.js`. If this fails it stops, because without it there's no list of PDFs.
2. It downloads every `…/registration/files/*.pdf` linked in that file. That includes the `deprecatedDoc` PDFs, which the portal UI never links. Spaces in names are URL-encoded: the bus G2 PDF is really named `NJTRANSIT_BUS_GTFSRT_G2 3.pdf`.
3. It downloads the five developer specs (see §3).
4. It runs `pdftotext -layout` on each PDF.
5. It rewrites `MANIFEST.tsv`.

As of 2026-12-23 that's 5 PDFs (BUSDATA V1, RailData V2.1, bus GTFS G2, bus GTFS V1 deprecated, rail GTFS-RT V1) and 5 specs.

## 2. Verify, and see what NJ Transit changed

```bash
git status --short docs/                           # only docs/reference/... may change; never docs/api/
git check-ignore -v docs/api/reference/pdf/*.pdf   # every PDF must be listed as ignored
git diff docs/reference/njtransit/MANIFEST.tsv      # a changed sha256 means a revised document
git diff --stat docs/reference/njtransit/swagger/   # spec changes: endpoints or fields
```

PDFs have no committed copy to diff against. To compare a revised PDF, save the old text before re-fetching (`cp -r docs/api/reference/text /tmp/njt-old`), then run `diff -u /tmp/njt-old/<name>.txt docs/api/reference/text/<name>.txt`.

## 3. The Swagger specs: what they are and how to use them

NJ Transit's API servers are ASP.NET apps that publish OpenAPI 3 ("Swagger") specs. A spec is the machine-readable contract: **every endpoint, and the exact name, type and default of every form field it accepts**. The PDFs explain meaning: rate limits, response examples, code tables like station codes and stop codes. **For field names, trust the spec.** The PDFs and the portal's sample calls have both been wrong or out of date (the portal sample calls use `raildata.njt.gov`, which doesn't resolve).

| Spec file | API | Browse it in Swagger UI |
|---|---|---|
| `pcsdata-BUSDV2.json` | Bus and light-rail data (`client.bus`) | https://pcsdata.njtransit.com/swagger/index.html?urls.primaryName=BUSDV2 |
| `pcsdata-GTFSG2.json` | Bus GTFS + GTFS-RT, G2 (`client.bus_gtfs_g2`) | https://pcsdata.njtransit.com/swagger/index.html?urls.primaryName=GTFSG2 |
| `pcsdata-GTFS.json` | Bus GTFS + GTFS-RT, V1, **deprecated** (`client.bus_gtfs`) | https://pcsdata.njtransit.com/swagger/index.html?urls.primaryName=GTFS |
| `raildata-RailData.json` | Rail data (`rail_client.rail`) | https://raildata.njtransit.com/swagger/index.html (RailData) |
| `raildata-GTFS.json` | Rail GTFS + GTFS-RT (`rail_client.rail_gtfs`) | https://raildata.njtransit.com/swagger/index.html?urls.primaryName=GTFS |

Raw JSON lives at `https://<host>/swagger/<name>/swagger.json`. The pcsdata dropdown also lists "PCSData V3". **Ignore it.** It's NJ Transit's internal bus operations console (dispatch, trip cancellation, PA announcements, user admin), not a developer API, and the script never downloads it.

How to read an entry: every developer endpoint is `POST` with a `multipart/form-data` body. Its form fields are under `paths → <path> → post → requestBody → content → multipart/form-data → schema → properties`. There are no query parameters and no JSON bodies. Every call except the token endpoint takes a `token` field. The token comes from the API's own `authenticateUser`/`getToken` endpoint.

Read the spec from the terminal instead of the JSON:

```bash
S=.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py
$S endpoints                  # all specs
$S endpoints --spec RailData  # one spec, e.g.:
#   POST /api/TrainData/getStationSchedule  (token:string, station:string='', NJTOnly:boolean=False)
#   POST /api/TrainData/getTrainStopList  (token:string, train:string)
```

The format is `field:type`, plus `=default` when the spec gives a default. A field with a default is optional.

**Don't use Swagger UI's "Try it out" against production.** Rail token endpoints allow 10 calls a day and `getStationSchedule` 5 a day. Use the test hosts (`testpcsdata.njtransit.com`, `testraildata.njtransit.com`) if you need to experiment, and never call `Usage/getUsage` or the token endpoints just to "test".

## 4. Check the gem against the specs

```bash
.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py check
```

It reads each public method in `lib/njtransit/resources/*.rb`, plus the auth paths in `client.rb` and `lib/njtransit.rb`. It works out which endpoint each method posts to and which form fields it sends, then compares those with the spec:

| Status | Meaning | Typical action |
|---|---|---|
| `ok` | Same field names as the spec | — |
| `MISMATCH` | The gem sends a field the spec doesn't define | **Likely bug.** NJ Transit appears to ignore unknown fields instead of rejecting them, so the call "works" but the value is lost. Rename the field to the spec's name |
| `UNSENT` | The spec defines a field the gem never sends | An optional feature to expose, or the correct name for a `MISMATCH` on the same line |
| `MISSING` | The spec has an endpoint the gem doesn't wrap | Decide whether it's worth adding |

The `[file:line #method]` tag points at the Ruby method. `--strict` exits 1 when there's any `MISMATCH`, which makes it usable in CI.

The check is a regex reading of the Ruby, not a parser. It handles the current layout: `post_form("…", key: value)`, `params[:key] = …`, and the `#{@api_prefix}` interpolation in `BusGTFS`, which expands to `/api/GTFS` and `/api/GTFSG2`. If a resource method is written differently and the output looks wrong, read the method before trusting the line.

As of 2026-12-23 it reports 4 `MISMATCH`es:
- `NJT_Only` on three rail schedule calls. The spec field is `NJTOnly`, a boolean, and only on `getStationSchedule`.
- `trainID` on `getTrainStopList`. The spec field is `train`.

Record findings in the gap table in `PORTAL_NOTES.md`.

## 5. Commit

Commit only `docs/reference/njtransit/` (and the notes, if you updated them). Leave `docs/api/` alone.

## Why not the browser

- PDFs open in Chrome's PDF viewer, which `get_page_text` can't read.
- The portal's doc pages (`/registration/appdoc?app=…`) show just one sample call per API.
- Portal sign-in is kept in `localStorage`, not a cookie, so scripted fetches always see the public site. That's fine, since nothing here needs a session. See `PORTAL_NOTES.md` for the signed-in experience.
