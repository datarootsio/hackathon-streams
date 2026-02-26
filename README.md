# Hackathon Streams

Ready-to-use Python scaffolding for building applications on real-time and near-real-time data streams.

## Data Sources

| Source | Type | Auth |
|--------|------|------|
| Wikipedia | SSE push stream | None required |
| Reddit | Polling via Atom RSS | None required |
| News API | HTTP polling | Free key at newsapi.org |
| GTFS-Realtime | Protobuf polling | Varies by agency |
| Moltbook | HTTP polling | Free API key |
| HackerNews | HTTP polling | None required |
| Bluesky | WebSocket push stream | None required |

## Quick Start

### 1. Install dependencies

```bash
uv sync
```

### 2. Try Wikipedia (no auth needed)

```bash
uv run python examples/wikipedia_example.py
```

You should see live Wikipedia edit events within seconds.

### 3. Set up API keys

```bash
cp .env.example .env
# Edit .env with your credentials
```

See **[SETUP.md](SETUP.md)** for step-by-step instructions on getting each key.

### 4. Run other examples

```bash
uv run python examples/reddit_example.py
uv run python examples/news_example.py
uv run python examples/gtfs_example.py
uv run python examples/moltbook_example.py
uv run python examples/hackernews_example.py
uv run python examples/bluesky_example.py
uv run python examples/multi_source_example.py
```

### 5. Run tests

```bash
uv sync --extra dev
uv run python -m pytest
```

## Architecture

All streams share a common `BaseStream[T]` interface:

```python
# Async iterator style
async for event in stream:
    print(event.source, event.payload)

# Callback style
stream.on_event(my_async_callback)
await stream.start()
```

Every event is wrapped in `StreamEvent[T]` with `source`, `received_at`, and `payload` fields.

See each source's README for detailed usage:
- [Wikipedia](src/streams/wikipedia/README.md)
- [Reddit](src/streams/reddit/README.md)
- [News API](src/streams/news/README.md)
- [GTFS-Realtime](src/streams/gtfs/README.md)
- [Moltbook](src/streams/moltbook/README.md)
- [HackerNews](src/streams/hackernews/README.md)
- [Bluesky](src/streams/bluesky/README.md)
