# NJTransit

[![Gem Version](https://badge.fury.io/rb/njtransit.svg)](https://badge.fury.io/rb/njtransit)

A Ruby gem for NJ Transit's real-time and schedule data — buses, trains, and light rail. Built to be easy to drop into AI agents, chatbots, and creative projects that need live transit data.

## What You Can Do

- **Real-time departures** — "When is the next bus/train?" with live arrival times and delay status
- **Train tracking** — GPS positions, speed, and delay info for every active train
- **Schedule lookups** — Full timetables via GTFS static data, not just the next hour
- **Stop discovery** — Find nearby stops by coordinates
- **Route planning** — Find which routes connect two stops
- **Light rail** — Hudson-Bergen, Newark, and RiverLINE via the same API
- **GTFS-RT feeds** — Raw protobuf feeds for alerts, trip updates, and vehicle positions

## Quick Start

### 1. Get API Credentials

Register at [developer.njtransit.com](https://developer.njtransit.com/registration) to get a username and password.

### 2. Install

```ruby
gem 'njtransit'
```

### 3. Configure

```ruby
require 'njtransit'

NJTransit.configure do |config|
  config.username = ENV['NJTRANSIT_USERNAME']
  config.password = ENV['NJTRANSIT_PASSWORD']
end
```

### 4. Start Querying

```ruby
# Two clients: one for buses/light rail, one for trains
client = NJTransit.client
rail_client = NJTransit.rail_client

# When is the next bus from Port Authority?
client.bus.departures(stop: "PABT", enrich: false)

# Next trains from NY Penn Station
rail_client.rail.train_schedule_19(station: "NY")

# Where is train #3837 right now?
rail_client.rail.train_stop_list(train_id: "3837")

# What stops are within 2000 feet of me?
client.bus.stops_nearby(lat: 40.878, lon: -74.221, radius: 2000, enrich: false)
# radius is in feet

# Light rail routes
client.bus.routes(mode: "HBLR")  # Hudson-Bergen Light Rail
```

## Keeping Auth Tokens Across Restarts

NJ Transit caps how many auth tokens you can create per day (as low as 5–10 on some endpoints). By default the gem caches tokens in memory, so every new process authenticates again. A service that restarts often (deploys, crash loops, containers) can hit the cap and be locked out for the rest of the day.

Configure a `token_store` to reuse tokens across restarts:

```ruby
NJTransit.configure do |config|
  # A JSON file (created with mode 0600)
  config.token_store = NJTransit::TokenStores::File.new("tmp/njtransit_tokens.json")

  # ...or, in Rails, any ActiveSupport cache (persists if its backend does)
  config.token_store = Rails.cache
end
```

A token store is any object with `read(key)`, `write(key, token)` and `delete(key)`; anything else raises `ArgumentError` when you assign it. Tokens are keyed by API host, auth endpoint and username (`njtransit:token:<base_url><auth_path>:<username>`), so clients and processes sharing a store share one token per API per account. When the API rejects a token (a 401/403, or a JSON error mentioning an invalid token at any status; NJ Transit answers HTTP 500), the gem deletes it from the store (unless another client already replaced it), authenticates, stores the new one and retries the request once. If the store itself fails, the gem warns on stderr and falls back to authenticating, so a broken cache never breaks requests. Within one process, renewal is single-flight per API: when several threads are rejected at once, one mints a token and the rest retry with it. Separate processes sharing a store are not coordinated, so each may mint once per rejection. `TokenStores::File` locks a `<path>.lock` file around each write, so several processes can share one file.

## Two Clients, One Gem

NJ Transit splits its API across two hosts. The gem handles this with two clients:

| Client | Host | What it covers |
|--------|------|----------------|
| `NJTransit.client` | pcsdata.njtransit.com | Buses, light rail, bus GTFS-RT |
| `NJTransit.rail_client` | raildata.njtransit.com | Trains, rail GTFS-RT |

Both authenticate automatically. The bus client also supports light rail by passing a `mode` parameter (`HBLR`, `NLR`, `RL`, or `ALL`).

## Capabilities Overview

### Bus & Light Rail (`client.bus`)

Real-time departures, routes, stops, directions, nearby stops/vehicles, and trip tracking. Most methods accept an `enrich` flag — set `enrich: false` if you haven't imported GTFS static data.

### Rail (`rail_client.rail`)

Train schedules (real-time and full-day), station alerts and delay messages, train stop lists, and live vehicle positions for every active train.

### GTFS Static Data

Full offline schedules imported into a local SQLite database. Useful for answering "what's the schedule tomorrow?" when the real-time API only shows the next hour.

```ruby
# Import once
NJTransit::GTFS.import("/path/to/gtfs/data")

# Then query
gtfs = NJTransit::GTFS.new
gtfs.schedule(route: "191", stop: "27005", date: Date.new(2026, 3, 28))
gtfs.routes_between(from: "WBRK", to: "PABT")
```

Rake tasks are also available: `rake njtransit:gtfs:import`, `rake njtransit:gtfs:status`, `rake njtransit:gtfs:clear`.

### GTFS-RT Feeds

Raw protobuf feeds for real-time alerts, trip updates, and vehicle positions:

```ruby
client.bus_gtfs.alerts            # Bus alerts
client.bus_gtfs.vehicle_positions # Bus vehicle positions
rail_client.rail_gtfs.trip_updates # Rail trip updates
```

A newer G2 version of the bus feeds is also available via `client.bus_gtfs_g2`.

Each GTFS-RT API issues its own auth tokens (a bus or rail API token is rejected there), so `bus_gtfs`, `bus_gtfs_g2` and `rail_gtfs` each log in at their own endpoint (`/api/GTFS/authenticateUser`, `/api/GTFSG2/authenticateUser`, `/api/GTFSRT/getToken`). They share the parent client's credentials and token store.

`Client#api_client(auth_path)` gives you the same kind of client for any other API on a host: it returns a client that logs in at `auth_path` and shares the parent's credentials, timeout, logging and token store (or the parent itself, if `auth_path` is its own endpoint):

```ruby
feeds = NJTransit.client.api_client("/api/GTFS/authenticateUser")
feeds.token_key # => "njtransit:token:https://pcsdata.njtransit.com/api/GTFS/authenticateUser:<username>"
```

## Using with Claude Code

Install the gem, then run the skill installer:

```sh
gem install njtransit
njtransit install-skill
```

This adds a `/njtransit` slash command to [Claude Code](https://claude.ai/code) (CLI, desktop app, and IDE extensions). Then ask transit questions from any session:

```
/njtransit when is the next train from NY Penn to Trenton?
/njtransit what buses stop near 40.878, -74.221?
/njtransit is the Northeast Corridor delayed?
```

Claude writes and runs Ruby code against the gem to answer your question. To remove the skill:

```sh
njtransit uninstall-skill
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NJTRANSIT_USERNAME` | API username | — |
| `NJTRANSIT_PASSWORD` | API password | — |
| `NJTRANSIT_LOG_LEVEL` | `silent`, `info`, or `debug` | `silent` |
| `NJTRANSIT_BASE_URL` | Bus API base URL | `https://pcsdata.njtransit.com` |
| `NJTRANSIT_TIMEOUT` | Request timeout (seconds) | `30` |
| `NJTRANSIT_GTFS_DATABASE_PATH` | SQLite database path | `~/.local/share/njtransit/gtfs.sqlite3` |

## Development

```sh
bin/setup          # Install dependencies
bundle exec rspec  # Run tests
bin/console        # Interactive prompt
```

### CI & Release

CI runs automatically on pull requests (RuboCop + RSpec on Ruby 3.2/3.3/3.4). Merging to main with a version bump triggers the release workflow, which publishes to RubyGems via Trusted Publishing and creates a GitHub release.

```sh
bin/ci-watch <pr-number>         # Check CI status for a PR
bin/ci-watch <pr-number> --poll  # Poll until CI completes
bin/release-watch                # Check release workflow status
bin/release-watch --poll         # Poll until gem is published
```

### API Reference

NJ Transit's official reference is a set of PDFs plus OpenAPI ("Swagger") specs, all downloadable without signing in. One script pulls them and checks the gem against them (Python 3.9+, standard library only; `pdftotext` from `brew install poppler` is optional and adds text copies of the PDFs):

```sh
.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py fetch      # download PDFs + specs
.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py endpoints  # list endpoints and form fields
.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py check      # compare lib/ with the specs
```

| Path | Contents | Committed |
|---|---|---|
| `docs/api/reference/` | NJ Transit's PDFs and their text copies | No (git-ignored, not for distribution) |
| `docs/reference/njtransit/swagger/` | Developer OpenAPI specs: the source of truth for form-field names | Yes |
| `docs/reference/njtransit/MANIFEST.tsv` | sha256 of every file, so a revised document shows up as a diff | Yes |
| `docs/reference/njtransit/PORTAL_NOTES.md` | How the developer portal works signed in vs. signed out, rate limits, and a gap analysis of the gem | Yes |

`check` reports `MISMATCH` when a method sends a form field the spec doesn't define (NJ Transit appears to ignore such fields rather than reject them), `UNSENT` for spec fields the gem never sends, and `MISSING` for endpoints the gem doesn't wrap. The full walkthrough, including how to browse each spec in Swagger UI, is in [`.claude/skills/fetch-njt-api-docs/SKILL.md`](.claude/skills/fetch-njt-api-docs/SKILL.md). In Claude Code, ask to "fetch the NJ Transit API docs" or "check the gem against the spec".

## Contributing

Bug reports and pull requests are welcome at [github.com/jayrav13/njtransit](https://github.com/jayrav13/njtransit).

## License

MIT — see [LICENSE](https://opensource.org/licenses/MIT).
