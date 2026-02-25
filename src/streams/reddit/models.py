"""Data models for Reddit submissions and comments."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class RedditPost:
    """A Reddit submission (link or text post)."""

    id: str
    subreddit: str
    title: str
    author: str
    url: str
    selftext: str
    score: int
    num_comments: int
    created_utc: datetime
    is_self: bool
    link_flair_text: str | None
    permalink: str

    @classmethod
    def from_submission(cls, submission) -> "RedditPost":
        """Parse a PRAW Submission object."""
        return cls(
            id=submission.id,
            subreddit=str(submission.subreddit),
            title=submission.title,
            author=str(submission.author) if submission.author else "[deleted]",
            url=submission.url,
            selftext=submission.selftext or "",
            score=submission.score,
            num_comments=submission.num_comments,
            created_utc=datetime.fromtimestamp(submission.created_utc, tz=timezone.utc),
            is_self=submission.is_self,
            link_flair_text=submission.link_flair_text,
            permalink=f"https://reddit.com{submission.permalink}",
        )


@dataclass(frozen=True)
class RedditComment:
    """A Reddit comment."""

    id: str
    subreddit: str
    author: str
    body: str
    score: int
    created_utc: datetime
    post_id: str
    depth: int
    permalink: str

    @classmethod
    def from_comment(cls, comment) -> "RedditComment":
        """Parse a PRAW Comment object."""
        return cls(
            id=comment.id,
            subreddit=str(comment.subreddit),
            author=str(comment.author) if comment.author else "[deleted]",
            body=comment.body or "",
            score=comment.score,
            created_utc=datetime.fromtimestamp(comment.created_utc, tz=timezone.utc),
            post_id=comment.link_id.replace("t3_", ""),
            depth=comment.depth if hasattr(comment, "depth") else 0,
            permalink=f"https://reddit.com{comment.permalink}",
        )
