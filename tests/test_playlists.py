"""
tests/test_playlists.py — Mixtape

Tests for playlist retrieval logic.
"""

import pytest
from app import createApp, db
from models import User, Song, Playlist, playlistEntries
from services.playlistService import createPlaylist, getPlaylistSongs


@pytest.fixture
def app():
  app = createApp({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
  with app.app_context():
    db.create_all()
    yield app
    db.drop_all()


@pytest.fixture
def seedPlaylist(app):
  """Create a playlist with 5 songs for testing."""
  with app.app_context():
    user = User(username="dj", email="dj@example.com")
    db.session.add(user)
    db.session.flush()

    songs = [Song(title=f"Track {i}", artist="Various", sharedBy=user.id) for i in range(1, 6)]
    db.session.add_all(songs)
    db.session.flush()

    playlist = Playlist(name="My Playlist", createdBy=user.id)
    db.session.add(playlist)
    db.session.flush()

    for i, song in enumerate(songs):
      db.session.execute(playlistEntries.insert().values(playlistId=playlist.id, songId=song.id, position=i + 1, addedBy=user.id))

    db.session.commit()
    yield {"user": user, "songs": songs, "playlist": playlist}


def test_playlistReturnsAllSongs(app, seedPlaylist):
  """
  get_playlist_songs should return all songs in the playlist.
  """
  with app.app_context():
    playlistId = seedPlaylist["playlist"].id
    songs = getPlaylistSongs(playlistId)
    assert len(songs) == 5  # Bug causes this to return 4


def test_playlistReturnsSongsInOrder(app, seedPlaylist):
  """Songs should be returned in position order."""
  with app.app_context():
    playlistId = seedPlaylist["playlist"].id
    songs = getPlaylistSongs(playlistId)
    titles = [s["title"] for s in songs]
    assert titles == ["Track 1", "Track 2", "Track 3", "Track 4", "Track 5"]


def test_emptyPlaylistReturnsEmptyList(app):
  """An empty playlist should return an empty list without error."""
  with app.app_context():
    user = User(username="newdj", email="newdj@example.com")
    db.session.add(user)
    db.session.flush()

    playlist = Playlist(name="Empty Playlist", createdBy=user.id)
    db.session.add(playlist)
    db.session.commit()

    songs = getPlaylistSongs(playlist.id)
    assert songs == []