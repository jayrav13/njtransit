#!/usr/bin/env bash
# Download NJ Transit's developer API reference material.
#
# Everything fetched here is public: none of it needs a portal sign-in, a
# token or credentials. The list of reference PDFs is not hard-coded; it is
# read from the portal's own appDocumentation.js, so renamed or new PDFs are
# picked up automatically.
#
# Usage (from the repo root):
#   .claude/skills/fetch-njt-api-docs/scripts/fetch-docs.sh [pdf-dir] [ref-dir]
#
#   pdf-dir  default docs/api/reference      git-IGNORED: NJ Transit's PDFs + text
#   ref-dir  default docs/reference/njtransit committed: specs, portal metadata, manifest
#
# Writes:
#   <pdf-dir>/pdf/*.pdf        reference PDFs (current + deprecated)
#   <pdf-dir>/text/*.txt       pdftotext -layout extraction of each PDF
#   <ref-dir>/swagger/*.json   developer OpenAPI specs from pcsdata / raildata
#   <ref-dir>/portal/*.js      the portal's API metadata script (source of the PDF links)
#   <ref-dir>/MANIFEST.tsv     file, bytes, sha256, source URL (one row per download)

set -euo pipefail

PDF_DIR="${1:-docs/api/reference}"
REF_DIR="${2:-docs/reference/njtransit}"
PORTAL="https://developer.njtransit.com/registration"
UA="njtransit-gem-docs-fetcher"

mkdir -p "$PDF_DIR"/{pdf,text} "$REF_DIR"/{swagger,portal}
MANIFEST="$REF_DIR/MANIFEST.tsv"
ROWS="$(mktemp)"
trap 'rm -f "$ROWS"' EXIT
FAILED=0

fetch() { # url dest
  local url="$1" dest="$2"
  if curl -sSfL -A "$UA" -m 120 -o "$dest.tmp" "$url"; then
    mv "$dest.tmp" "$dest"
    printf '%s\t%s\t%s\t%s\n' "$(basename "$dest")" "$(wc -c < "$dest" | tr -d ' ')" \
      "$(shasum -a 256 "$dest" | cut -d' ' -f1)" "$url" >> "$ROWS"
    echo "ok   $dest"
  else
    rm -f "$dest.tmp"
    echo "FAIL $url" >&2
    FAILED=$((FAILED + 1))
  fi
}

# 1. Portal metadata: lists every API's doc PDF, deprecated PDF and sample calls.
fetch "$PORTAL/appDocumentation.js" "$REF_DIR/portal/appDocumentation.js"
[ -s "$REF_DIR/portal/appDocumentation.js" ] || { echo "cannot read portal metadata; aborting" >&2; exit 1; }

# 2. Every PDF the portal links (docURL, docURL2, deprecatedDoc). Names can contain spaces.
while IFS= read -r url; do
  fetch "${url// /%20}" "$PDF_DIR/pdf/$(basename "$url")"
done < <(grep -oE 'https://developer\.njtransit\.com/registration/files/[^"]+\.pdf' \
           "$REF_DIR/portal/appDocumentation.js" | sort -u)

# 3. Developer OpenAPI specs. pcsdata's "v3" spec is NJ Transit's internal
#    operations console, not a developer API, and is deliberately skipped.
for spec in BUSDV2 GTFS GTFSG2; do
  fetch "https://pcsdata.njtransit.com/swagger/$spec/swagger.json" "$REF_DIR/swagger/pcsdata-$spec.json"
done
for spec in RailData GTFS; do
  fetch "https://raildata.njtransit.com/swagger/$spec/swagger.json" "$REF_DIR/swagger/raildata-$spec.json"
done

# 4. Text extraction for grepping and diffing.
if command -v pdftotext >/dev/null; then
  for pdf in "$PDF_DIR"/pdf/*.pdf; do
    pdftotext -layout "$pdf" "$PDF_DIR/text/$(basename "${pdf%.pdf}").txt"
  done
else
  echo "pdftotext not found (brew install poppler); skipped text extraction" >&2
fi

# 5. Manifest, sorted so a re-fetch only shows a diff when a document changed.
{ printf 'file\tbytes\tsha256\tsource\n'; sort "$ROWS"; } > "$MANIFEST"

echo
echo "PDFs + text: $PDF_DIR (git-ignored)"
echo "Manifest:    $MANIFEST"
[ "$FAILED" -eq 0 ] || { echo "$FAILED download(s) failed" >&2; exit 1; }
