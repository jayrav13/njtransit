# NJ Transit Developer Portal: signed-in vs. public

Notes from a walkthrough of `developer.njtransit.com` on 2026-12-23. The signed-in side was explored in Chrome with an account approved for all five developer APIs. The public side was checked with plain `curl` (no cookies, no storage) and by reading the portal's route table in its JS bundle (`/registration/assets/index-*.js`). Run `.claude/skills/fetch-njt-api-docs/scripts/fetch_docs.py fetch` to get the reference files. The Swagger specs, portal metadata and `MANIFEST.tsv` are committed in this folder. The PDFs and their text copies are downloaded to the git-ignored `docs/api/reference/` folder and are never committed.

## TL;DR

- **The signed-in portal is a thin shell.** It shows which APIs you're approved for, your profile, and a usage page (broken at the time of writing). There's no API catalog beyond your own approvals, no API keys, no request console and no extra docs.
- **Every piece of real reference material is public.** That covers the PDFs, the Swagger specs, the partner GTFS zips, the RSS feeds and the ATIS full-schedule zips. A sign-in isn't needed to download any of it, and the gem's docs tooling never needs a session.
- **The real reference is in the PDFs and Swagger specs, not the portal pages.** Each per-API doc page shows only one token call and one sample data call.
- **The portal contradicts itself on the rail host.** Doc pages and `appDocumentation.js` say `raildata.njt.gov`. The User Guide, the Swagger UI, the PDFs and the portal's own usage script say `raildata.njtransit.com`. On 2026-12-23, **`raildata.njt.gov` does not resolve in DNS.** Keep `raildata.njtransit.com`.

## How sign-in works

| Aspect | Detail |
|---|---|
| App | React single-page app served under `/registration/`. Every route returns the same HTML shell with HTTP 200, signed in or not, and the JS decides what to render. |
| Session | Stored in **`localStorage`**, not cookies. The keys are `__DEVREG_TOKEN__KEY__` (production), `__DEVREG_TOKEN__KEY___TEST` (test environment), `__DEV_SIGN_USER_NAME__` and `__DEV_SIGN_USER_TYPE__`. `document.cookie` is empty. |
| Consequence | `curl`, `WebFetch` and any cookie-jar tool always see the public experience. The signed-in UI can only be seen in a real browser profile that has those keys. |
| Backend | The portal calls `https://pcsauth.njtransit.com/PCSAuth/gui/*` (test: `testpcsauth.njtransit.com`). Calls seen: `getApps`, `getApprovedApps`, `getPendingApps`, `getUser`, `updateUser`, `requestapp`, `newUserRequest`, `resetpassword`, `getTempPassword`. |
| Route guard | `/dashboard/*` is wrapped in a guard that sends you to `/login` (keeping `from`) when no user is set. `/admin/*` has its own separate admin login (`/admin/login`) and is unrelated to developer accounts. |
| Magic link | `/entry?token=…&app=…` signs you in with a token and redirects to `/dashboard`. Otherwise it shows "This access link is invalid or has expired." |
| Bot check | Pages load a Cloudflare challenge script, and the registration flow uses a reCAPTCHA-style assessment (`/registration/assessments`, min score 0.7). Plain `curl` of static assets and `/registration/files/*.pdf` is not challenged. |

## Route by route

| Route | Public (signed out) | Signed in |
|---|---|---|
| `/` | Landing page: "Build with NJ TRANSIT data", Register / User Guide / Sign In, and an **API Catalog** built from `getApps` minus `window.hiddenApps` | Same page; no redirect |
| `/login`, `/register`, `/reset`, `/previousreset` | Auth forms. Register is a 5-step wizard: your info, email code, username/password, select APIs + intended use, terms | Reachable but pointless |
| `/docs` (User Guide) | Full guide with the public header (User Guide / Sign In) | **Same content.** The header changes to show your username and a "Back to Dashboard" button |
| `/appdoc?app=<NAME>` | **Available.** The same doc component in the public layout | The same component inside the dashboard layout, plus a "My APIs" button. **The content is identical.** |
| `/dashboard` | Redirects to `/login` | Redirects to `/dashboard/apps` |
| `/dashboard/apps` (My APIs) | Login | A progress strip (Pending, Approved, then a count of Active) and one card per approved API, each with an **Active** badge, "View documentation" and "Unsubscribe" |
| `/dashboard/docs` | Login | "Your API Documentation" (links to `/appdoc` for **approved, non-hidden** apps only), plus the same partner GTFS zips, RSS feeds and line-icons link as the public User Guide |
| `/dashboard/usage` | Login, or "Sign in to view your API usage." | Should be a per-app, per-day usage table with a "Filter by app" dropdown and sortable columns. **Broken on 2026-12-23:** it showed "Could not load usage data. Please try again later." and sent no request to the usage API |
| `/dashboard/profile` | Login | An editable form: Full Name, Email, Phone, Company, Address, City, State (dropdown), ZIP, and Save Changes. There are no credentials, keys, tokens or password-change fields |
| `/admin/*` | Admin login | Not available to developer accounts |

### What being signed in adds

1. **Your approval status per API**, along with **Unsubscribe**, which is the only action you can take on an API in the UI. There is no "Request another API" button on My APIs, even though the User Guide says you can request access "from My APIs".
2. **Hidden apps show up.** `ATIS_GTFS` ("NJT full schedule across modes") is in `window.hiddenApps`, so the public catalog and the User Guide's API Catalog leave it out. It only appears on My APIs for accounts subscribed to it. Its doc page is just two links: `https://www.njtransit.com/bus_data.zip` (~50 MB) and `https://www.njtransit.com/rail_data.zip` (~3 MB). **Both download without any sign-in or token.**
3. **Profile editing.**
4. **Usage**, when it works.

Nothing else. In particular, signing in doesn't give you **API keys or tokens**: you mint those yourself by calling each API's token endpoint with your portal username and password. There's also **no Swagger "try it" UI, no larger rate limits and no extra PDFs.**

### Other hidden apps

`window.hiddenApps` (in `/registration/appDocumentation.js`) also hides `ATIS-GTFS`, `BUSConsoleAPI`, `InventoryApp`, `PCSAuthADMIN`, `RailDataInternal`, `njtransit.com` and `Passcomm Hub`. These are NJ Transit internal applications on the same auth system and aren't for developers.

## Where the real reference lives (all public)

| API | Token endpoint | PDF | Swagger spec |
|---|---|---|---|
| BUSDATA | `pcsdata…/api/BUSDV2/authenticateUser` | `NJTRANSIT_BUSDATA_V1.pdf` (15 pp) | `pcsdata…/swagger/BUSDV2/swagger.json` |
| RailData | `raildata…/api/TrainData/getToken` | `NJTRANSIT_RailData_API_V2_1.pdf` (63 pp) | `raildata…/swagger/RailData/swagger.json` |
| GTFS-BUS (G2) | `pcsdata…/api/GTFSG2/authenticateUser` | `NJTRANSIT_BUS_GTFSRT_G2 3.pdf` (10 pp) | `pcsdata…/swagger/GTFSG2/swagger.json` |
| GTFS-BUS (V1, **deprecated**) | `pcsdata…/api/GTFS/authenticateUser` | `NJTRANSIT_BUS_GTFSRT_V1.pdf` (6 pp), not linked anywhere in the UI | `pcsdata…/swagger/GTFS/swagger.json` |
| GTFS-RAIL | `raildata…/api/GTFSRT/getToken` | `NJTRANSIT_Rail_GTFSRT_V1.pdf` (7 pp) | `raildata…/swagger/GTFS/swagger.json` |
| ATIS_GTFS | none | none | none (static zips) |

Other public resources: 16 partner-agency GTFS zips (Academy, Atlantic County, Broadway, Burlington shuttles, Coach USA, Cumberland, Gloucester, Hunterdon, Lakeland, Seastreak, SJTA, Somerset, Sussex, Trans-Bridge, Tuckerton, Warren County). Four RSS 2.0 feeds: `https://www.njtransit.com/rss/{RailAdvisories,BusAdvisories,LightRailAdvisories,CustomerNotices}_feed.xml`. A zip of line icons.

**Don't use the pcsdata Swagger UI's "PCSData V3" spec** (`/swagger/v3/swagger.json`). It documents NJ Transit's internal bus operations console (`BUSConsole/*`, `Reports/*`, `TTS/*`, `User/*`): dispatching and cancelling trips, station PA announcements, user administration. It sits next to the developer specs in the same Swagger UI but isn't part of any developer subscription.

### Inconsistencies in the portal

- **Rail host:** see the TL;DR. `raildata.njt.gov` appears only in `appDocumentation.js`'s sample calls.
- **Deprecation notice never shown:** `appDocumentation.js` gives GTFS-BUS a `deprecatedMessage` ("The old version of GTFS will be deprecated soon. Please switch the newer version.") and a `deprecatedDoc` link, but the bundled UI never renders either. The only way to learn that bus GTFS V1 (`/api/GTFS/*`) is going away is to read the script.
- **Token life:** blank for GTFS-RAIL, so its page reads "Each token is valid for hours." Elsewhere it's 24.
- **User Guide token example:** posts to `raildata.njtransit.com/api/getToken`, which isn't a real path. The real ones are `/api/TrainData/getToken` and `/api/GTFSRT/getToken`.
- **Support addresses:** both `PassComm@njtransit.com` and `ProductionPasscomm@njtransit.com` (in the PDFs) are given.
- **Test environment:** every account is provisioned in both test and production (`testpcsdata.njtransit.com`, `testraildata.njtransit.com`, `testpcsauth.njtransit.com`), and the PDFs urge developing against test. The portal stores a separate test-environment token.

## Rate limits, as documented

| Scope | Limit | Source |
|---|---|---|
| Rail `getToken` + `isValidToken` (TrainData and GTFSRT) | **10/day**, reset at midnight | RailData PDF, Rail GTFS-RT PDF |
| Rail `getStationSchedule` | **5/day**; call once after about 1:30 AM | RailData PDF |
| Rail data and vehicle calls | 40,000/day | RailData PDF, User Guide |
| Rail GTFS-RT feeds | Unlimited | Rail GTFS-RT PDF |
| Bus token | "Rate-limited", number unpublished; tokens last about 24 h | BUSDATA PDF, portal |

Hitting a limit returns `{"errorMessage": "Daily usage limit:10. Your current daily usage: 11"}`.

## How the gem compares to the reference (as of v1.3.1)

| # | Finding | Gem | Reference | Severity |
|---|---|---|---|---|
| 1 | `getTrainStopList` parameter name | sends `trainID` (`rail.rb:31`) | `train` (PDF + Swagger) | **Bug**: the train ID is likely ignored, so `train_stop_list` would return the all-null "train not found" payload. Not yet confirmed against the live API |
| 2 | `getStationSchedule` filter | sends `NJT_Only: "1"` | `NJTOnly`, boolean, default **false** | **Likely bug**: the filter is probably ignored, so Amtrak trains are included despite `njtonly: "1"`. Not yet confirmed against the live API |
| 3 | `getTrainSchedule` / `getTrainSchedule19Rec` | send `NJT_Only` | not a parameter of either | Harmless extra field; remove it |
| 4 | `getTrainSchedule19Rec` `line` filter | missing | optional `line` (line code) | Missing feature |
| 5 | `isValidToken` (TrainData and GTFSRT) | missing | documented, 10/day | Missing; low value given the limit |
| 6 | `BUSDV2/getServerTime` | missing | in Swagger, not the PDF | Missing (undocumented) |
| 7 | `getBusDV` `minutesRequested`, `maxVariants`, `sortMode` | missing | in Swagger, not the PDF | Missing (undocumented); could extend `departures` past the 1-hour window |
| 8 | `getBusDV` `IP` | not sent | documented, purpose unexplained | Ignore |
| 9 | Bus GTFS V1 (`client.bus_gtfs`, `/api/GTFS/*`) | supported, and the default | "will be deprecated soon" (hidden notice) | Point users to `bus_gtfs_g2`; plan a deprecation |
| 10 | `Usage/getUsage` (`username`, `token`) on raildata | missing | in the User Guide | Missing feature |
| 11 | ATIS_GTFS zips (`bus_data.zip`, `rail_data.zip`) | not wrapped | public, no auth | Nice fit for `rake gtfs:import` |
| 12 | Partner-agency GTFS zips, RSS advisories | not wrapped | public | Optional |
| 13 | Test environment | `NJTRANSIT_BASE_URL` covers pcsdata only; no rail override | test hosts documented | Missing env var for the rail host |
| 14 | Rail host | `raildata.njtransit.com` | portal sample calls say `raildata.njt.gov` (doesn't resolve) | **Keep the current host** |
| 15 | Bus endpoints (10) | all covered | — | ✓ |
| 16 | G2 + rail GTFS-RT feeds (4 each) | all covered | — | ✓ |

The G2 static zip adds `trips_internal.txt` alongside the standard GTFS files. The GTFS importer should be checked for it.
