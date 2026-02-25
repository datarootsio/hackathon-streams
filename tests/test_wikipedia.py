"""Tests for Wikipedia stream and models."""

from datetime import datetime

import pytest

from streams.wikipedia.models import WikiEdit


SAMPLE_EVENT = {
    "wiki": "enwiki",
    "title": "Artificial intelligence",
    "namespace": 0,
    "user": "TestUser",
    "bot": False,
    "type": "edit",
    "minor": True,
    "comment": "Fixed typo",
    "length": {"old": 1000, "new": 1010},
    "revision": {"old": 123456, "new": 123457},
    "timestamp": 1700000000,
    "server_name": "en.wikipedia.org",
    "meta": {"uri": "https://en.wikipedia.org/wiki/Artificial_intelligence"},
}


def test_wiki_edit_from_event():
    edit = WikiEdit.from_event(SAMPLE_EVENT)

    assert edit.wiki == "enwiki"
    assert edit.title == "Artificial intelligence"
    assert edit.namespace == 0
    assert edit.user == "TestUser"
    assert edit.is_bot is False
    assert edit.is_new_page is False
    assert edit.is_minor is True
    assert edit.comment == "Fixed typo"
    assert edit.old_length == 1000
    assert edit.new_length == 1010
    assert edit.delta == 10
    assert edit.server_name == "en.wikipedia.org"
    assert edit.id == 123457


def test_wiki_edit_new_page():
    data = dict(SAMPLE_EVENT, type="new")
    edit = WikiEdit.from_event(data)
    assert edit.is_new_page is True


def test_wiki_edit_delta_negative():
    data = dict(SAMPLE_EVENT, length={"old": 2000, "new": 1500})
    edit = WikiEdit.from_event(data)
    assert edit.delta == -500


def test_wiki_edit_missing_length():
    data = dict(SAMPLE_EVENT, length=None)
    edit = WikiEdit.from_event(data)
    assert edit.old_length == 0
    assert edit.new_length == 0
    assert edit.delta == 0


def test_wiki_edit_revision_url():
    edit = WikiEdit.from_event(SAMPLE_EVENT)
    assert "en.wikipedia.org" in edit.revision_url
    assert "123457" in edit.revision_url


def test_wiki_edit_timestamp():
    edit = WikiEdit.from_event(SAMPLE_EVENT)
    assert isinstance(edit.timestamp, datetime)


def test_wiki_edit_frozen():
    edit = WikiEdit.from_event(SAMPLE_EVENT)
    with pytest.raises(Exception):
        edit.title = "something else"  # type: ignore
