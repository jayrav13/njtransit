# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Documentation Sync

Any change that affects public behavior, configuration, dependencies, or the release process **must** update every relevant doc surface **in the same PR**. Docs that go stale silently are worse than docs that are missing — readers learn not to trust them.

### Which doc owns which kind of change

| Change | Update |
|---|---|
| New or changed public API (method signature, return shape, error class raised) | `README.md` (capability section + relevant examples), `CHANGELOG.md` |
| New resource class or API host | `CLAUDE.md` Architecture section, `README.md` "Two Clients" table, `CHANGELOG.md` |
| Quick Start, install or headline capabilities | `README.md`, `docs/index.md` (the GitHub Pages landing page at jayravaliya.com/njtransit) |
| New environment variable | `README.md` "Environment Variables" table, `CHANGELOG.md` if user-visible |
| GTFS schema or data-layer changes | `CLAUDE.md` "GTFS Static Layer" section, `README.md` "GTFS Static Data" section if it surfaces in usage |
| New rake task | `README.md` (where rake tasks are listed), `CHANGELOG.md` |
| RubyGems metadata change (runtime deps, license, URLs, summary) | `njtransit.gemspec`, `CHANGELOG.md` |
| New `bin/` script | `README.md` "Development" or "CI & Release" section, `CHANGELOG.md` |
| CI workflow change | `.github/workflows/ci.yml`, `README.md` "CI & Release" section if it changes the user-facing flow |
| Release workflow change | `.github/workflows/release.yml`, `README.md` "CI & Release" section if it changes the user-facing flow, `CLAUDE.md` Git Workflow section if the process changes |
| Git workflow change (issue/branch/commit conventions) | `CLAUDE.md` Git Workflow section |
| `install-skill` / CLI behavior change | `README.md` "Using with Claude Code" section, `CHANGELOG.md` |

If a change clearly touches multiple categories, all of them apply. If it touches none of them (refactors, internal cleanup with no behavior change), no docs change is required — but call that out in the PR description so it's intentional, not an oversight.

## Architecture

### Two Clients

The gem wraps two separate NJ Transit API hosts with a single `Client` class:

- **`NJTransit.client`** → `pcsdata.njtransit.com` — Bus, light rail, bus GTFS-RT
- **`NJTransit.rail_client`** → `raildata.njtransit.com` — Rail/train, rail GTFS-RT

Both use the same `Client` class with different `base_url` and `auth_path`. Authentication is token-based and handled automatically (with transparent re-auth on token expiry).

### Resource Classes (`lib/njtransit/resources/`)

- `Bus` — real-time bus/light rail API (departures, routes, stops, vehicles)
- `Rail` — real-time rail API (schedules, station messages, vehicle tracking)
- `BusGTFS` — bus GTFS-RT feeds (protobuf). Also used for G2 feeds via `api_prefix` param
- `RailGTFS` — rail GTFS-RT feeds (protobuf)

### GTFS Static Layer (`lib/njtransit/gtfs/`)

SQLite-backed offline schedule data. Import from GTFS zip, then query via `NJTransit::GTFS.new`:
- `Database` — Sequel SQLite connection and schema
- `Importer` — parses GTFS txt files into SQLite
- `Models` — `Stop`, `Route`
- `Queries` — `RoutesBetween`, `Schedule`

### Key Patterns

- **`enrich` flag**: Bus API methods default to `enrich: true`, which joins GTFS static data (lat/lon, route names). Use `enrich: false` if GTFS isn't imported or you don't need it.
- **`mode` parameter**: Bus methods default to `mode: "BUS"`. Pass `"HBLR"`, `"NLR"`, `"RL"`, or `"ALL"` for light rail.
- **`stops_nearby` radius**: The radius parameter is in **feet**, not miles.
- **Token store**: Auth tokens go through a pluggable `token_store` (`lib/njtransit/token_stores.rb`): any object with `read`/`write`/`delete`, such as `TokenStores::File` or `Rails.cache`. The default is one shared `TokenStores::Memory` per process. Tokens are per API: each GTFS-RT resource (`bus_gtfs`, `bus_gtfs_g2`, `rail_gtfs`) gets its own client via `Client#api_client` with its own auth endpoint, and keys include the auth path. A rejected token (401/403, or a JSON error matching /invalid token/i at any status — NJ Transit uses HTTP 500) is deleted from the store and the request retried once, on both the JSON and raw (GTFS-RT) paths. Renewal (`renew_token!`) is single-flight under a per-token-key `Monitor` shared by every client in the process: the store entry is deleted only if it still holds the rejected token, and a token another thread or client already stored is reused without minting. Cross-process races are not coordinated. `api_client`, `NJTransit.client` and `NJTransit.rail_client` memoize under a lock.
- **Raw responses**: GTFS-RT methods (`bus_gtfs`, `rail_gtfs`) return binary protobuf data via `post_form_raw`.

## Testing

```bash
bundle exec rspec              # Run all specs
bundle exec rspec spec/file.rb # Run a specific spec file
```

All API calls are stubbed — no credentials needed for tests.

## Git Workflow

Every change follows this process: Issue -> Branch -> Implement -> Commit -> PR -> CI -> Merge -> Release -> Cleanup.

### 1. Create Issue

- Create a GitHub issue describing the work
- Add the `claude` label to issues created by Claude
- For human-created issues: add `claude:reviewed` label after reviewing (not both labels on same issue)
- Include a **Success Criteria** section with testable checkbox items:
  ```markdown
  ## Success Criteria
  - [ ] Feature X works as described
  - [ ] All existing tests pass
  - [ ] New tests added for feature X
  ```
- Note `*Co-authored by Claude*` if applicable

### 2. Create Branch

Branch naming convention:
```
fix/<issue-number>-<brief-description>
```

Examples:
- `fix/15-add-schedule-parsing`
- `fix/23-fix-departure-times`

### 3. Implement

- Write code and tests
- Update issue checkboxes as criteria are met
- Bump version in `lib/njtransit/version.rb`
- Add entry to `CHANGELOG.md` under `[Unreleased]`

**Every PR must include** a version bump and changelog entry. Dependabot PRs are exempt.

Follow [Semantic Versioning](https://semver.org/):
- **PATCH** (0.0.x): Bug fixes, minor doc updates
- **MINOR** (0.x.0): New features, new API methods
- **MAJOR** (x.0.0): Breaking changes to public API

### 4. Commit

Every commit must include:
- `Closes #<issue-number>` in the commit message body
- Co-authorship footer:
  ```
  Co-Authored-By: Claude <noreply@anthropic.com>
  ```

Example:
```
Add user authentication with Devise

Closes #12

Co-Authored-By: Claude <noreply@anthropic.com>
```

### 5. Push & Create PR

- Push branch to origin
- Create PR using `gh pr create`
- Include `*Co-authored by Claude*` in PR body
- Always use **merge commits** (not squash)

### 6. Monitor CI

```bash
bin/ci-watch <pr-number>              # Check once
bin/ci-watch <pr-number> --poll       # Poll every 10s until done
bin/ci-watch <pr-number> --poll 30    # Poll every 30s
```

Exit codes: `0` = all passed, `1` = failed, `2` = still in progress.

- **Exit 0**: notify user and await instruction to merge
- **Exit 1**: investigate the failure, propose a fix — do NOT merge
- **Exit 2**: check again later

Do NOT merge the PR automatically. Wait for explicit user instruction.

### 7. Merge PR

After CI passes and user gives explicit instruction:

```bash
gh pr merge <pr-number> --merge
```

### 8. Monitor Release

If version was bumped, a release workflow runs automatically on merge to main:
1. Runs the test suite
2. Builds the gem
3. Publishes to RubyGems (via Trusted Publishing / OIDC)
4. Creates a GitHub release with the gem attached

```bash
bin/release-watch                # Check once
bin/release-watch --poll         # Poll every 15s until done
bin/release-watch --poll 30      # Poll every 30s
```

Exit codes: `0` = gem published, `1` = workflow failed, `2` = still in progress.

- **Exit 0**: gem is live on RubyGems — proceed to cleanup
- **Exit 1**: investigate failure, propose fix — do NOT delete branch
- **Exit 2**: check again later

### 9. Cleanup (only after release is healthy)

```bash
git checkout main
git pull origin main
git branch -d <branch-name>
git push origin --delete <branch-name>
git fetch --prune
```

Do NOT delete the branch if the release failed — it may be needed for fixes.

## Overview and setup

`njtransit` is a published Ruby gem (RubyGems, MIT) for NJ Transit real-time and schedule data: bus and rail departures, train tracking, GTFS static schedules loaded into a local SQLite DB, stop discovery, route planning, light rail, and raw GTFS-RT protobuf feeds. It is built to be dropped into AI agents and ships a Claude Code skill installer (`install-skill`, see `exe/`). Consumed by `nimbus`.

Stack: Ruby >= 3.2.0 (`.ruby-version` is 3.2), Faraday + Typhoeus, Sequel + SQLite3, RSpec, RuboCop, lefthook.

```bash
bin/setup               # bundle install
bundle exec rspec       # tests (all HTTP stubbed; no credentials needed)
bin/console
```

- Runtime credentials come from the NJ Transit developer portal (developer.njtransit.com): `NJTRANSIT_USERNAME`, `NJTRANSIT_PASSWORD`. Optional: `NJTRANSIT_LOG_LEVEL`, `NJTRANSIT_BASE_URL` (bus/pcsdata host only; there is no rail-host override), `NJTRANSIT_TIMEOUT`, `NJTRANSIT_GTFS_DATABASE_PATH` (default `~/.local/share/njtransit/gtfs.sqlite3`).
- `.mcp.json.example` / `.mcp.json.sample` are templates for a local MCP config; do not commit a filled-in copy.
- Official API reference: run the `fetch-njt-api-docs` skill (`.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py fetch`; `check` compares the gem with the specs). NJ Transit's PDFs land in git-ignored `docs/api/reference/` and must not be committed. The Swagger specs, `MANIFEST.tsv` and `PORTAL_NOTES.md` (signed-in vs. public portal, and a gap analysis of the gem against the reference) are committed in `docs/reference/njtransit/`. Check form-field names against the Swagger specs: a misnamed field appears to be ignored rather than rejected, so mistakes fail quietly.
