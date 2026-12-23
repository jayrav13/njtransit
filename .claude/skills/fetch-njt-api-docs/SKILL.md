---
name: fetch-njt-api-docs
description: Pull NJ Transit's official developer API reference (BUSDATA, RailData, bus GTFS G2 and deprecated V1, rail GTFS-RT PDFs plus the matching Swagger/OpenAPI specs) into this repo, with text extractions and a checksum manifest. Use when asked to fetch, download, refresh or diff the NJ Transit API docs or PDFs, to check the gem against the official reference, or when a doc link on developer.njtransit.com changes.
---

# Fetch NJ Transit API reference docs

Everything here is **public**: no developer-portal sign-in, token or credentials are needed. The script reads NJ Transit's own list of doc links, so nothing is hard-coded.

## Where things go

| Path | Contents | In git? |
|---|---|---|
| `docs/api/reference/pdf/*.pdf` | NJ Transit's reference PDFs | **No.** `/docs/api/` is git-ignored ("not for distribution"). Never `git add -f` these |
| `docs/api/reference/text/*.txt` | `pdftotext -layout` copies of the PDFs, for grepping | No (ignored) |
| `docs/reference/njtransit/swagger/*.json` | Developer OpenAPI specs (pcsdata BUSDV2/GTFS/GTFSG2, raildata RailData/GTFS) | Yes |
| `docs/reference/njtransit/portal/appDocumentation.js` | The portal's per-API metadata: PDF links, sample calls, token life, hidden deprecation notices | Yes |
| `docs/reference/njtransit/MANIFEST.tsv` | One row per file: name, bytes, sha256, source URL | Yes |
| `docs/reference/njtransit/PORTAL_NOTES.md` | Signed-in vs. public portal notes and the gem gap analysis | Yes (hand-written, not produced by the script) |

## Walkthrough

### 1. Prerequisites
```bash
cd "$(git rev-parse --show-toplevel)"   # run from the repo root
command -v curl shasum >/dev/null && echo ok
command -v pdftotext || brew install poppler   # optional: without it, no text extraction
```

### 2. Pull everything
```bash
.claude/skills/fetch-njt-api-docs/scripts/fetch-docs.sh
```
Each file prints `ok <path>`. Any failure prints `FAIL <url>`, and the script exits 1 after trying the rest. To send output elsewhere, pass `[pdf-dir] [ref-dir]` as arguments.

What happens, in order:
1. It downloads `https://developer.njtransit.com/registration/appDocumentation.js`. If this fails, it stops: without it there's no list of PDFs.
2. It finds every `…/registration/files/*.pdf` URL in that file. That includes the `deprecatedDoc` PDFs, which the portal UI never links. It downloads them, URL-encoding spaces (the bus G2 PDF is really named `NJTRANSIT_BUS_GTFSRT_G2 3.pdf`).
3. It downloads the five developer Swagger specs from `https://pcsdata.njtransit.com/swagger/<name>/swagger.json` and `https://raildata.njtransit.com/swagger/<name>/swagger.json`.
4. It runs `pdftotext -layout` on each PDF.
5. It rewrites `MANIFEST.tsv`, sorted, with no timestamps, so it only shows a diff when a document actually changed.

As of 2026-12-23 that's 5 PDFs (BUSDATA V1, RailData V2.1, bus GTFS G2, bus GTFS V1 deprecated, rail GTFS-RT V1) and 5 specs.

### 3. Verify
```bash
git status --short docs/                  # only docs/reference/... may show changes; never docs/api/
git check-ignore -v docs/api/reference/pdf/*.pdf   # every PDF must be reported as ignored
column -t -s $'\t' docs/reference/njtransit/MANIFEST.tsv
file docs/api/reference/pdf/*.pdf         # each should say "PDF document"
```

### 4. See what NJ Transit changed
```bash
git diff docs/reference/njtransit/MANIFEST.tsv     # changed sha256 = revised document
git diff --stat docs/reference/njtransit/swagger/  # spec changes (endpoints, parameters)
```
For a changed PDF there's no committed copy to diff against. Before re-fetching, save the old text (`cp -r docs/api/reference/text /tmp/njt-old`), then `diff -u /tmp/njt-old/<name>.txt docs/api/reference/text/<name>.txt`.

### 5. Check the gem against the spec
```bash
python3 - <<'EOF'
import json, glob
for f in sorted(glob.glob('docs/reference/njtransit/swagger/*.json')):
    d = json.load(open(f))
    for path, ops in d['paths'].items():
        for method, op in ops.items():
            props = [k for c in op.get('requestBody', {}).get('content', {}).values()
                       for k in c['schema'].get('properties', {})]
            print(f.split('/')[-1], method.upper(), path, props)
EOF
grep -n 'post_form' lib/njtransit/resources/*.rb
```
Compare form-field names exactly. A misnamed field appears to be ignored rather than rejected, so a misspelled parameter fails quietly. For example, the spec says `train`, not `trainID`, and `NJTOnly`, not `NJT_Only`. Record the findings in the gap table in `PORTAL_NOTES.md`.

### 6. Commit
Commit only `docs/reference/njtransit/` (and the notes, if you updated them). Leave `docs/api/` alone.

## Why not the browser

- The PDFs open in Chrome's PDF viewer, which `get_page_text` can't read.
- The portal's doc pages (`/registration/appdoc?app=…`) show just one sample call per API. The real reference is in the PDFs and specs.
- Portal sign-in is kept in `localStorage`, not a cookie, so `curl` always sees the public site. That's fine, since nothing here needs a session. See `PORTAL_NOTES.md` for the signed-in experience.

## Don't

- Don't fetch or call `pcsdata.njtransit.com/swagger/v3/swagger.json` ("PCSData API v3"). It's NJ Transit's internal bus operations console (dispatch, trip cancellation, PA announcements, user admin), not a developer API.
- Don't call `getToken`, `isValidToken` or `Usage/getUsage` to "test" access. Rail token endpoints allow 10 calls a day.
- Don't use `raildata.njt.gov` from the portal's sample calls. It doesn't resolve; use `raildata.njtransit.com`.
