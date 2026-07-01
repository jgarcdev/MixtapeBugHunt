"""
tests/test_search.py — Mixtape

Tests for song search logic.
"""

import pytest
from app import createApp, db
from models import User, Song, Tag, songTags
from services.searchService import searchSongs


@pytest.fixture
def app():
  app = createApp({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
  with app.app_context():
    db.create_all()
    yield app
    db.drop_all()


@pytest.fixture
def seedSongs(app):
  """Create a set of songs with varying tag counts for testing."""
  with app.app_context():
    user = User(username="sharer", email="sharer@example.com")
    db.session.add(user)
    db.session.flush()

    tagRap = Tag(name="rap")
    tagHiphop = Tag(name="hip-hop")
    tagBoomBap = Tag(name="boom bap")
    tagIndie = Tag(name="indie")
    db.session.add_all([tagRap, tagHiphop, tagBoomBap, tagIndie])
    db.session.flush()

    # Song with NO tags
    songNoTags = Song(title="Midnight Drive", artist="The Wanderers", genre="indie rock", sharedBy=user.id)

    # Song with ONE tag
    songOneTag = Song(title="Block Party", artist="Street Collective", genre="hip-hop", sharedBy=user.id)

    # Song with THREE tags — this one will duplicate in search results with the bug
    songMultiTags = Song(title="Crown Heights Anthem", artist="Borough Kings", genre="rap", sharedBy=user.id)

    db.session.add_all([songNoTags, songOneTag, songMultiTags])
    db.session.flush()

    # Assign tags
    db.session.execute(songTags.insert().values(songId=songOneTag.id, tagId=tagRap.id))
    db.session.execute(songTags.insert().values(songId=songMultiTags.id, tagId=tagRap.id))
    db.session.execute(songTags.insert().values(songId=songMultiTags.id, tagId=tagHiphop.id))
    db.session.execute(songTags.insert().values(songId=songMultiTags.id, tagId=tagBoomBap.id))

    db.session.commit()
    yield {
      "user": user,
      "song_no_tags": songNoTags,
      "song_one_tag": songOneTag,
      "song_multi_tags": songMultiTags,
    }


def test_searchReturnsMatchingSongs(app, seedSongs):
  """A basic search returns songs whose title or artist matches the query."""
  with app.app_context():
    results = searchSongs("Borough")
    titles = [r["title"] for r in results]
    assert "Crown Heights Anthem" in titles


def test_searchReturnsNoDuplicatesSingleTagSong(app, seedSongs):
  """A song with one tag should appear exactly once in search results."""
  with app.app_context():
    results = searchSongs("Block Party")
    matching = [r for r in results if r["title"] == "Block Party"]
    assert len(matching) == 1


def test_searchReturnsNoDuplicatesMultiTagSong(app, seedSongs):
  """
  A song with multiple tags should appear exactly once in search results.
  """
  with app.app_context():
    results = searchSongs("Crown Heights")
    matching = [r for r in results if r["title"] == "Crown Heights Anthem"]
    assert len(matching) == 1  # Should be 1, bug causes it to be 3


def test_searchReturnsNoDuplicatesNoTagSong(app, seedSongs):
  """A song with no tags should appear exactly once in search results."""
  with app.app_context():
    results = searchSongs("Midnight Drive")
    matching = [r for r in results if r["title"] == "Midnight Drive"]
    assert len(matching) == 1


def test_searchReturnsEmptyForNoMatch(app, seedSongs):
  """A search with no matching songs returns an empty list."""
  with app.app_context():
    results = searchSongs("zzz_no_match_zzz")
    assert results == []