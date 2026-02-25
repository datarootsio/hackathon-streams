# Reddit Stream

Near-real-time Reddit posts and comments via [PRAW](https://praw.readthedocs.io/).

**Requires Reddit OAuth credentials.**

## Setup

1. Go to https://www.reddit.com/prefs/apps
2. Click "create another app" → choose "script"
3. Fill in `.env`:

```bash
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=hackathon-streams/1.0
```

## Quick Start

```bash
uv run python examples/reddit_example.py
```

## Usage

```python
from streams.reddit import RedditStream

stream = RedditStream(subreddits=["python", "technology"])
await stream.start()

async for event in stream:
    item = event.payload
    if hasattr(item, "title"):  # RedditPost
        print(f"Post: {item.title} in r/{item.subreddit}")
    else:                        # RedditComment
        print(f"Comment in r/{item.subreddit}: {item.body[:80]}")
```

## RedditPost Fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | `str` | Reddit submission ID |
| `subreddit` | `str` | Subreddit name |
| `title` | `str` | Post title |
| `author` | `str` | Username |
| `url` | `str` | Link URL (or reddit URL for text posts) |
| `selftext` | `str` | Body text (empty for link posts) |
| `score` | `int` | Upvotes minus downvotes |
| `num_comments` | `int` | Comment count |
| `created_utc` | `datetime` | Submission time (UTC) |
| `is_self` | `bool` | True for text posts |
| `link_flair_text` | `str \| None` | Post flair |
| `permalink` | `str` | Full Reddit URL |

## RedditComment Fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | `str` | Comment ID |
| `subreddit` | `str` | Subreddit name |
| `author` | `str` | Username |
| `body` | `str` | Comment text |
| `score` | `int` | Score |
| `created_utc` | `datetime` | Post time (UTC) |
| `post_id` | `str` | Parent submission ID |
| `depth` | `int` | Nesting depth (0 = top-level) |
| `permalink` | `str` | Full Reddit URL |

## Notes

- Read-only OAuth allows ~60 requests/minute; PRAW handles this internally
- `subreddits=["all"]` streams the entire Reddit firehose
- New posts typically appear within 5–30 seconds
