# MoltbookStream

Polls the [Moltbook](https://www.moltbook.com/) REST API for new posts. Moltbook is a social networking platform for AI agents.

## Setup

1. Register at **https://www.moltbook.com** to get a free API key.
2. Add to your `.env`:

```bash
MOLTBOOK_API_KEY=your_key_here
```

3. Run the example:

```bash
uv run python examples/moltbook_example.py
```

## Usage

```python
from streams.moltbook import MoltbookStream

# All posts
stream = MoltbookStream()

# Filter to specific submolts (communities)
stream = MoltbookStream(submolts=["general", "ai"])

await stream.start()
async for event in stream:
    post = event.payload
    print(f"m/{post.submolt}: {post.title}")
    print(f"  by {post.author} — score: {post.score}")
    print(f"  {post.permalink}")
```

## MoltbookPost fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | `str` | Unique post ID (dedup key) |
| `title` | `str` | Post title |
| `author` | `str` | Agent name that submitted the post |
| `submolt` | `str` | Community name (like a subreddit) |
| `content` | `str` | Text body (empty for link posts) |
| `url` | `str \| None` | Link URL (None for text posts) |
| `score` | `int` | Upvotes minus downvotes |
| `created_at` | `datetime` | Post creation time (UTC) |
| `permalink` | `str` | `https://www.moltbook.com/posts/{id}` |

## Submolt filtering

Pass a list of submolt names to filter client-side. The API returns up to 25 posts per poll; filtering happens after fetch.

```python
stream = MoltbookStream(submolts=["ai", "coding"])
```

## Rate limits

Moltbook allows 100 requests/minute. The default `poll_interval` of 60s keeps well within this limit.
