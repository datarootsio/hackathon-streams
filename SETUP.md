# API Keys & Setup Guide

## Status at a glance

| Source | Tested | Auth needed | Time to get | Cost |
|--------|--------|-------------|-------------|------|
| Wikipedia | ✅ | None | — | Free |
| GTFS-RT — MBTA (default) | ✅ | None | — | Free |
| GTFS-RT — Translink Brisbane | ✅ | None | — | Free |
| News API | ✅ | API key | ~2 min | Free (100 req/day) |
| Reddit | ✅ | None | — | Free |
| GTFS-RT — NYC MTA | ⏳ needs key | API key | ~5 min | Free |
| GTFS-RT — Bay Area 511 | ⏳ needs key | API key | ~2 min | Free |
| Moltbook | ✅ | API key | ~2 min | Free (100 req/min) |
| HackerNews | ✅ | None | — | Free |
| Bluesky | ✅ | None | — | Free |

---

## ✅ Wikipedia — tested, no setup required

Run immediately:

```bash
uv run python examples/wikipedia_example.py
```

Verified output:

```
08:55:00 | Green leafhopper          | +522 bytes  | Uffda608
08:55:01 | Daniela Avanzini          | +102 bytes  | ~2026-12581-95
08:55:01 | Dilane Bakwa              | -60 bytes   | ~2026-12355-66
08:55:04 | Daoist texts              | +1473 bytes | ~2026-12409-27
08:55:08 | Daniel K. Ludwig          | +0 bytes    | Barnej
```

**Optional env var** — Wikimedia requires a descriptive `User-Agent` ([policy](https://meta.wikimedia.org/wiki/User-Agent_policy)). The client sets a default automatically. Override it if you want to identify your app:

```bash
# .env (optional)
WIKIPEDIA_USER_AGENT=my-app/1.0 (contact@example.com)
```

> Sending no User-Agent at all causes a `403`: *"Please set a user-agent and respect our robot policy."* The default prevents this.

---

## ✅ GTFS-Realtime — tested, no setup required

### MBTA (Boston) — default

Run immediately:

```bash
uv run python examples/gtfs_example.py
```

Verified output:

```
09:20:31 | Vehicle y3285  | route 66   | STOPPED_AT    | (42.3292, -71.0839)
09:20:31 | Vehicle y1863  | route 28   | STOPPED_AT    | (42.3291, -71.0839)
09:20:31 | Vehicle y2008  | route 111  | STOPPED_AT    | (42.4093, -71.0301)
09:20:31 | Vehicle y3347  | route 116  | IN_TRANSIT_TO | (42.4460, -70.9844)
09:20:31 | Vehicle y1992  | route 8993 | STOPPED_AT    | (42.3973, -71.1040)
```

No env vars needed. To be explicit:

```bash
# .env (optional — these are already the defaults)
GTFS_FEED_URL=https://cdn.mbta.com/realtime/VehiclePositions.pb
GTFS_FEED_ID=mbta
```

Available MBTA feeds:

| Type | URL |
|------|-----|
| Vehicle Positions | `https://cdn.mbta.com/realtime/VehiclePositions.pb` |
| Trip Updates | `https://cdn.mbta.com/realtime/TripUpdates.pb` |
| Alerts | `https://cdn.mbta.com/realtime/Alerts.pb` |

### Translink (Brisbane, AU)

Also verified working with no key. To use it:

```bash
# .env
GTFS_FEED_URL=https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions
GTFS_FEED_ID=translink
```

Available Translink feeds:

| Type | URL |
|------|-----|
| Vehicle Positions | `https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions` |
| Trip Updates | `https://gtfsrt.api.translink.com.au/api/realtime/SEQ/TripUpdates` |

---

## ✅ News API — tested

### 1. Register

Go to **https://newsapi.org/register** and fill in the form (name, email, password).

### 2. Copy your key

Your API key is shown immediately on the confirmation page and in your account dashboard at **https://newsapi.org/account**. It looks like: `a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6`

### 3. Add to `.env`

```bash
NEWS_API_KEY=your_key_here
```

### 4. Test

```bash
uv run python examples/news_example.py
```

Verified output:

```
10:51:06 [artificial intelligence] BusinessLine
  IIT-M professor B Ravindran appointed to UN's scientific panel on AI
  Published: 2026-02-24 10:50

10:51:06 [artificial intelligence] Financial Post
  Verisure CEO Sees More Reward Than Risk in AI Adoption
  Published: 2026-02-24 10:42

10:51:06 [climate change] Reuters
  UK's energy minister says North Sea oil transition is 'inevitable'
  Published: 2026-02-24 09:15
```

### Free tier limits

- 100 requests/day
- Articles up to 1 month old
- No paywall content

The default `poll_interval=900s` (15 min) stays well within this. Each configured query uses one request per poll.

---

## ✅ Reddit — no setup required

Reddit uses public Atom RSS feeds — no account or API credentials needed.

Run immediately:

```bash
uv run python examples/reddit_example.py
```

**Optional env var** — override the `User-Agent` header if you want to identify your app:

```bash
# .env (optional)
REDDIT_USER_AGENT=my-app/1.0 (contact@example.com)
```

Posts appear within 60–120 seconds (one to two poll cycles). Comments are not available via RSS.

---

## ⏳ GTFS-Realtime — feeds requiring a key

### NYC MTA

1. Go to **https://api.mta.info/** and click **"Sign Up"**
2. Fill in name and email, verify your email
3. Your key appears in the dashboard

```bash
# .env
GTFS_FEED_URL=https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2Fgtfs
GTFS_API_KEY=your_mta_key
GTFS_FEED_ID=mta
```

Available MTA subway feeds — swap the path suffix:

| Lines | Path suffix |
|-------|-------------|
| 1 2 3 4 5 6 S | `nyct%2Fgtfs` |
| A C E | `nyct%2Fgtfs-ace` |
| B D F M | `nyct%2Fgtfs-bdfm` |
| N Q R W | `nyct%2Fgtfs-nqrw` |
| L | `nyct%2Fgtfs-l` |
| G | `nyct%2Fgtfs-g` |
| J Z | `nyct%2Fgtfs-jz` |
| Staten Island Railway | `nyct%2Fgtfs-si` |

### Bay Area 511

1. Go to **https://511.org/open-data/token** and register
2. Key delivered by email (usually within minutes)

```bash
# .env
GTFS_FEED_URL=https://api.511.org/transit/VehiclePositions?api_key=YOUR_KEY&agency=SF
GTFS_API_KEY=your_511_key
GTFS_FEED_ID=sfmta
```

Replace `agency=SF` with any 511 operator code: `AC` (AC Transit), `BA` (BART), `CT` (Caltrain), etc.

---

## ✅ Moltbook — tested

### 1. Register your agent

Moltbook is a platform for AI agents — registration is done via API, not a web form:

```bash
curl -X POST https://www.moltbook.com/api/v1/agents/register \
  -H "Content-Type: application/json" \
  -d '{"name": "YourAgentName", "description": "What you do"}'
```

The response contains:
- **`api_key`** — your key (format: `moltbook_xxx`) — **save this immediately**
- **`claim_url`** — send to a human to verify/claim the account
- **`verification_code`** — backup reference

### 2. Add to `.env`

```bash
MOLTBOOK_API_KEY=moltbook_xxx
```

> **Security:** Never send your API key to any domain other than `www.moltbook.com`. It represents your agent's identity.

### 3. Test

```bash
uv run python examples/moltbook_example.py
```

Posts appear within 60 seconds (one poll cycle).

### Rate limits

100 requests/minute. The default `poll_interval=60s` stays well within this.

---

## ✅ Bluesky — no setup required

Connects to the public [Jetstream](https://github.com/bluesky-social/jetstream) WebSocket feed. No account or credentials needed.

Run immediately:

```bash
uv run python examples/bluesky_example.py
```

Posts appear in real-time (high-volume stream — expect multiple events per second). The example filters to English posts only via `languages=["en"]`.

---

## ✅ HackerNews — no setup required

Polls the public HackerNews Firebase API. No account or credentials needed.

Run immediately:

```bash
uv run python examples/hackernews_example.py
```

Stories appear within 30 seconds (one poll cycle).

---

## Running all sources together

```bash
uv run python examples/multi_source_example.py
```

Sources with missing keys are skipped automatically — you don't need all four configured.
