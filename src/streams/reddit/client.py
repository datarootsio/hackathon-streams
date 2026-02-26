"""Reddit stream client using public Atom RSS feeds — no auth required."""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET

import httpx

from streams.base import PollingStream
from streams.config import RedditConfig
from streams.reddit.models import RedditPost

logger = logging.getLogger(__name__)

_ATOM = "http://www.w3.org/2005/Atom"

_DEFAULT_SUBREDDITS: list[str] = [
    # AI & Machine Learning (15)
    "MachineLearning",
    "artificial",
    "deeplearning",
    "reinforcementlearning",
    "LocalLLaMA",
    "ChatGPT",
    "singularity",
    "mlops",
    "computervision",
    "agi",
    "learnmachinelearning",
    "tensorflow",
    "PyTorch",
    "neuralnetworks",
    "StableDiffusion",
    # Data (10)
    "datascience",
    "dataengineering",
    "datasets",
    "bigdata",
    "analytics",
    "BusinessIntelligence",
    "SQL",
    "database",
    "PostgreSQL",
    "apachekafka",
    # Python (10)
    "Python",
    "learnpython",
    "django",
    "flask",
    "FastAPI",
    "pyspark",
    "numpy",
    "pandas",
    "jupyter",
    "pythontips",
    # Programming & SWE (10)
    "programming",
    "softwareengineering",
    "Futurology",
    "compsci",
    "coding",
    "ExperiencedDevs",
    "learnprogramming",
    "AskProgramming",
    "SoftwareArchitecture",
    "algorithms",
    "ProgrammerHumor",
    # Web & Languages (10)
    "webdev",
    "javascript",
    "typescript",
    "node",
    "golang",
    "rust",
    "cpp",
    "java",
    "scala",
    "dotnet",
    # DevOps & Cloud (10)
    "devops",
    "kubernetes",
    "docker",
    "aws",
    "googlecloud",
    "azure",
    "terraform",
    "serverless",
    "sysadmin",
    "homelab",
    # Tech & Security (10)
    "technology",
    "hardware",
    "gadgets",
    "opensource",
    "linux",
    "netsec",
    "cybersecurity",
    "networking",
    "selfhosted",
    "commandline",
    # Tools & Platforms (10)
    "github",
    "git",
    "vim",
    "vscode",
    "emacs",
    "obsidian",
    "productivity",
    "hacking",
    "ReverseEngineering",
    "LifeProTips",
    # Career & Community (10)
    "cscareerquestions",
    "developeropinions",
    "agile",
    "microservices",
    "cscareers",
    "ITCareerQuestions",
    "techjobs",
    "remotework",
    "freelance",
    "startups",
    # Data Science Tools (5)
    "rstats",
    "tableau",
    "PowerBI",
    "elasticsearch",
    "redis",
    # Random
    "AskReddit",
    "Funny",
    "Gaming",
    "WorldNews",
    "TodayILearned",
]


def _parse_rss(xml_text: str, subreddit: str) -> list[RedditPost]:
    """Parse an Atom RSS feed response into RedditPost objects."""
    posts: list[RedditPost] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        logger.warning("Failed to parse RSS XML for r/%s", subreddit)
        return posts

    for entry in root.findall(f"{{{_ATOM}}}entry"):
        try:
            posts.append(RedditPost.from_atom_entry(entry, subreddit))
        except Exception:
            logger.debug("Failed to parse entry from r/%s", subreddit, exc_info=True)

    return posts


class RedditStream(PollingStream[RedditPost]):
    """
    Streams Reddit posts via public Atom RSS feeds.

    No authentication required. Polls each subreddit's /new/.rss feed
    every 60 seconds and deduplicates by post ID.

    Example::

        stream = RedditStream(subreddits=["python", "machinelearning"])
        await stream.start()
        async for event in stream:
            print(event.payload)
    """

    source_name = "reddit"
    poll_interval = 60.0

    def __init__(
        self,
        subreddits: list[str] | None = None,
        config: RedditConfig | None = None,
    ) -> None:
        super().__init__()
        self._subreddits = subreddits if subreddits is not None else _DEFAULT_SUBREDDITS
        self._config = config or RedditConfig.from_env()

    async def _fetch_batch(self) -> list[RedditPost]:
        posts: list[RedditPost] = []
        headers = {"User-Agent": self._config.user_agent}
        async with httpx.AsyncClient(headers=headers, timeout=15.0) as client:
            for subreddit in self._subreddits:
                url = f"https://www.reddit.com/r/{subreddit}/new/.rss?limit=25"
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    posts.extend(_parse_rss(response.text, subreddit))
                except httpx.HTTPStatusError as e:
                    logger.warning("Reddit RSS error for r/%s: %s", subreddit, e)
                except Exception:
                    logger.exception("Failed to fetch r/%s RSS", subreddit)
        return posts

    def _item_id(self, item: RedditPost) -> str:
        return item.id
