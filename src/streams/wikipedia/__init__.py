"""Wikipedia SSE stream — no authentication required."""

from streams.wikipedia.client import WikipediaStream
from streams.wikipedia.models import WikiEdit

__all__ = ["WikipediaStream", "WikiEdit"]
