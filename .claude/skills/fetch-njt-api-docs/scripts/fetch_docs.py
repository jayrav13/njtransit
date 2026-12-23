#!/usr/bin/env python3
"""Pull NJ Transit's developer API reference and check the gem against it.

Standard library only (Python 3.9+). Run from the repo root.

  fetch_docs.py fetch      Download the reference PDFs (git-ignored) and the
                           developer Swagger/OpenAPI specs (committed).
  fetch_docs.py endpoints  List every endpoint and form field the specs define.
  fetch_docs.py check      Compare the specs with lib/njtransit/resources/*.rb:
                           wrong field names, unsent fields, unwrapped endpoints.

Everything fetched is public: no developer-portal sign-in, token or credentials.
The PDF list is not hard-coded; it is read from the portal's own
appDocumentation.js, so renamed or new PDFs are picked up automatically.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

PORTAL = "https://developer.njtransit.com/registration"
PDF_LINK = re.compile(r"https://developer\.njtransit\.com/registration/files/[^\"]+\.pdf")
USER_AGENT = "njtransit-gem-docs-fetcher"

# Developer-facing OpenAPI specs: (saved name, URL). pcsdata's "v3" spec is
# NJ Transit's internal operations console, not a developer API: never add it.
SPECS = [
    ("pcsdata-BUSDV2", "https://pcsdata.njtransit.com/swagger/BUSDV2/swagger.json"),
    ("pcsdata-GTFS", "https://pcsdata.njtransit.com/swagger/GTFS/swagger.json"),
    ("pcsdata-GTFSG2", "https://pcsdata.njtransit.com/swagger/GTFSG2/swagger.json"),
    ("raildata-RailData", "https://raildata.njtransit.com/swagger/RailData/swagger.json"),
    ("raildata-GTFS", "https://raildata.njtransit.com/swagger/GTFS/swagger.json"),
]

# How each Ruby resource's interpolated path prefix expands.
GTFS_PREFIXES = {"bus_gtfs.rb": ["/api/GTFS", "/api/GTFSG2"]}


# ---------------------------------------------------------------- fetch


def download(url: str, dest: Path) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return data


def cmd_fetch(args: argparse.Namespace) -> int:
    pdf_dir, ref_dir = Path(args.pdf_dir), Path(args.ref_dir)
    for d in (pdf_dir / "pdf", pdf_dir / "text", ref_dir / "swagger", ref_dir / "portal"):
        d.mkdir(parents=True, exist_ok=True)

    rows: list[tuple[str, int, str, str]] = []
    failed = 0

    def get(url: str, dest: Path) -> bytes | None:
        nonlocal failed
        try:
            data = download(url, dest)
        except Exception as exc:  # noqa: BLE001 - report and keep going
            print(f"FAIL {url}: {exc}", file=sys.stderr)
            failed += 1
            return None
        rows.append((dest.name, len(data), hashlib.sha256(data).hexdigest(), url))
        print(f"ok   {dest}")
        return data

    # 1. Portal metadata: lists every API's doc PDF, deprecated PDF and sample calls.
    meta = get(f"{PORTAL}/appDocumentation.js", ref_dir / "portal" / "appDocumentation.js")
    if meta is None:
        print("cannot read portal metadata; aborting", file=sys.stderr)
        return 1

    # 2. Every PDF it links (docURL, docURL2, deprecatedDoc). Names can contain spaces.
    for url in sorted(set(PDF_LINK.findall(meta.decode("utf-8", "replace")))):
        name = urllib.parse.unquote(url.rsplit("/", 1)[1])
        get(url.replace(" ", "%20"), pdf_dir / "pdf" / name)

    # 3. Developer OpenAPI specs.
    for name, url in SPECS:
        get(url, ref_dir / "swagger" / f"{name}.json")

    # 4. Text extraction for grepping and diffing.
    if shutil.which("pdftotext"):
        for pdf in sorted((pdf_dir / "pdf").glob("*.pdf")):
            subprocess.run(
                ["pdftotext", "-layout", str(pdf), str(pdf_dir / "text" / f"{pdf.stem}.txt")],
                check=True,
            )
    else:
        print("pdftotext not found (brew install poppler); skipped text extraction", file=sys.stderr)

    # 5. Manifest, sorted and timestamp-free, so it only diffs when a document changed.
    manifest = ref_dir / "MANIFEST.tsv"
    lines = ["file\tbytes\tsha256\tsource"] + ["\t".join(map(str, r)) for r in sorted(rows)]
    manifest.write_text("\n".join(lines) + "\n")

    print(f"\nPDFs + text: {pdf_dir} (git-ignored)\nManifest:    {manifest}")
    if failed:
        print(f"{failed} download(s) failed", file=sys.stderr)
        return 1
    return 0


# ---------------------------------------------------------------- specs


def load_specs(ref_dir: Path) -> dict[str, dict[str, dict[str, str]]]:
    """{spec name: {path: {form field: type}}} from the committed swagger files."""
    out: dict[str, dict[str, dict[str, str]]] = {}
    files = sorted((ref_dir / "swagger").glob("*.json"))
    if not files:
        sys.exit(f"no specs in {ref_dir / 'swagger'}; run `fetch` first")
    for f in files:
        spec = json.loads(f.read_text())
        paths: dict[str, dict[str, str]] = {}
        for path, ops in spec.get("paths", {}).items():
            op = ops.get("post") or next(iter(ops.values()))
            fields: dict[str, str] = {}
            for content in op.get("requestBody", {}).get("content", {}).values():
                for k, v in content.get("schema", {}).get("properties", {}).items():
                    fields[k] = v.get("type", "?") + (f"={v['default']!r}" if "default" in v else "")
            for p in op.get("parameters", []):
                fields[p["name"]] = p.get("schema", {}).get("type", "?")
            paths[path] = fields
        out[f.stem] = paths
    return out


def cmd_endpoints(args: argparse.Namespace) -> int:
    for name, paths in load_specs(Path(args.ref_dir)).items():
        if args.spec and args.spec.lower() not in name.lower():
            continue
        print(f"== {name}")
        for path, fields in paths.items():
            shown = ", ".join(f"{k}:{t}" for k, t in fields.items())
            print(f"  POST {path}  ({shown})")
    return 0


# ---------------------------------------------------------------- check


def gem_calls(lib: Path) -> dict[str, dict[str, object]]:
    """{api path: {"fields": set, "where": "file:line method"}} from resource classes."""
    calls: dict[str, dict[str, object]] = {}
    for rb in sorted((lib / "resources").glob("*.rb")):
        src = rb.read_text()
        public = src.split("\n      private\n", 1)[0]  # skip private helpers
        for m in re.finditer(r"^      def (\w+).*?(?=^      def |\Z)", public, re.S | re.M):
            body = m.group(0)
            pm = re.search(r'post_form(?:_raw)?\(\s*"([^"]+)"', body)
            if not pm:
                continue
            raw = pm.group(1)
            first_line = body.split("\n", 1)[1] if "\n" in body else body
            fields = set(re.findall(r"(?<![:\w])(\w+):\s", first_line))
            fields |= set(re.findall(r"params\[:(\w+)\]", body))
            fields.add("token")  # every resource call sends the token
            line = src[: src.find(body)].count("\n") + 1
            where = f"{rb.relative_to(lib.parent.parent)}:{line} #{m.group(1)}"
            prefixes = GTFS_PREFIXES.get(rb.name, [""])
            for prefix in prefixes:
                path = raw.replace("#{@api_prefix}", prefix)
                calls[path] = {"fields": fields, "where": where}
    # Auth endpoints live in client.rb and lib/njtransit.rb: they send username + password.
    for rb in lib.parent.rglob("*.rb"):
        for path in re.findall(r'"(/api/\w+/(?:authenticateUser|getToken))"', rb.read_text()):
            calls.setdefault(path, {"fields": {"username", "password"}, "where": str(rb.relative_to(lib.parent.parent))})
    return calls


def cmd_check(args: argparse.Namespace) -> int:
    specs = load_specs(Path(args.ref_dir))
    calls = gem_calls(Path(args.lib))
    problems = 0
    for name, paths in specs.items():
        print(f"== {name}")
        for path, spec_fields in paths.items():
            call = calls.get(path)
            if call is None:
                print(f"  MISSING   {path}  (not wrapped by the gem; fields: {', '.join(spec_fields) or '-'})")
                continue
            sent = call["fields"]
            unknown = sorted(sent - spec_fields.keys())
            unsent = sorted(spec_fields.keys() - sent)
            if unknown:
                problems += 1
                print(f"  MISMATCH  {path}  gem sends {unknown}, spec has no such field  [{call['where']}]")
            if unsent:
                print(f"  UNSENT    {path}  spec fields the gem never sends: {unsent}  [{call['where']}]")
            if not unknown and not unsent:
                print(f"  ok        {path}")
    print(
        "\nMISMATCH = the gem sends a field name the spec doesn't define (likely a bug: "
        "NJ Transit appears to ignore unknown fields rather than reject them).\n"
        "UNSENT   = an optional feature the gem doesn't expose, or a field it fills elsewhere.\n"
        "MISSING  = an endpoint the gem doesn't wrap."
    )
    return 1 if problems and args.strict else 0


# ---------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref-dir", default="docs/reference/njtransit", help="committed specs/manifest (default: %(default)s)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="download PDFs (git-ignored) and specs (committed)")
    f.add_argument("--pdf-dir", default="docs/api/reference", help="git-ignored PDF output (default: %(default)s)")
    f.set_defaults(func=cmd_fetch)

    e = sub.add_parser("endpoints", help="list endpoints and form fields from the specs")
    e.add_argument("--spec", help="only specs whose name contains this, e.g. RailData")
    e.set_defaults(func=cmd_endpoints)

    c = sub.add_parser("check", help="compare the specs with lib/njtransit/resources")
    c.add_argument("--lib", default="lib/njtransit", help="gem source (default: %(default)s)")
    c.add_argument("--strict", action="store_true", help="exit 1 if any MISMATCH is found")
    c.set_defaults(func=cmd_check)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
