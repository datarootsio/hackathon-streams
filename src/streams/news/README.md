# News API Stream

Near-real-time news articles via [News API](https://newsapi.org/) (HTTP polling).

**Requires a free API key.**

## Setup

1. Register at https://newsapi.org/register (free)
2. Fill in `.env`:

```bash
NEWS_API_KEY=your_api_key_here
```

## Quick Start

```bash
uv run python examples/news_example.py
```

## Usage

```python
from streams.news import NewsStream

stream = NewsStream(queries=["machine learning", "climate change"])
await stream.start()

async for event in stream:
    article = event.payload
    print(f"[{article.query}] {article.title}")
    print(f"  {article.url}")
```

## NewsArticle Fields

| Field | Type | Description |
|-------|------|-------------|
| `source_id` | `str \| None` | News source identifier |
| `source_name` | `str` | Human-readable source name |
| `author` | `str \| None` | Article author |
| `title` | `str` | Article headline |
| `description` | `str \| None` | Article summary |
| `url` | `str` | Article URL |
| `url_to_image` | `str \| None` | Header image URL |
| `published_at` | `datetime` | Publication time |
| `content` | `str \| None` | Article body (truncated at 200 chars on free tier) |
| `query` | `str` | Search query that surfaced this article |

## Rate Limits

| Plan | Requests/day | Recommended `poll_interval` |
|------|-------------|---------------------------|
| Free | 100 | 900s (default) |
| Developer | 500 | 180s |
| Business | Unlimited | 60s |

The client uses a token-bucket rate limiter to stay within the daily limit.

## Notes

- Free tier returns articles up to 1 month old
- Articles are deduplicated by URL across polls
- Multiple queries consume one API request each
