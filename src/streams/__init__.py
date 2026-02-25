"""Hackathon Streams — real-time data source scaffolding."""

from streams.base import BaseStream, PollingStream, StreamEvent, StreamError

__all__ = ["BaseStream", "PollingStream", "StreamEvent", "StreamError"]
