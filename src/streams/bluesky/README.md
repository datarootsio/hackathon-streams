# Bluesky Stream

Streams new posts from [Bluesky](https://bsky.app) via the public [Jetstream](https://github.com/bluesky-social/jetstream) WebSocket feed. No authentication required.

## Quick start

```python
from streams.bluesky import BlueskyStream

stream = BlueskyStream(languages=["en"])
await stream.start()
async for event in stream:
    post = event.payload
    print(f"{post.text}")
    print(f"  {post.permalink}")
```

## API

**Endpoint**: `wss://jetstream2.us-east.bsky.network/subscribe?wantedCollections=app.bsky.feed.post`

Events are JSON messages pushed in real-time. Only `kind=commit` + `operation=create` events for `app.bsky.feed.post` are yielded.

## `BSkyPost` fields

| Field | Type | Description |
|-------|------|-------------|
| `uri` | `str` | AT Protocol URI: `at://{did}/app.bsky.feed.post/{rkey}` |
| `author_did` | `str` | Author's decentralized identifier |
| `text` | `str` | Post text (up to 300 graphemes) |
| `langs` | `list[str]` | Language codes declared by the author, e.g. `["en"]` |
| `created_at` | `datetime` | Post creation time (UTC) |
| `permalink` | `str` | `https://bsky.app/profile/{did}/post/{rkey}` |

## Configuration

No environment variables required. Optionally filter by language client-side:

```python
# Only English posts
stream = BlueskyStream(languages=["en"])

# All languages (default)
stream = BlueskyStream()
```

Note: `languages` filters against the `langs` field declared by the author. Posts with no `langs` set are excluded when a language filter is active.
