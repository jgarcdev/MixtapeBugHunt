"""
tests/test_notifications.py — Mixtape

Tests for notification creation logic.
"""

import pytest
from app import createApp, db
from models import User, Song, Notification
from services.notificationService import rateSong


@pytest.fixture
def app():
  app = createApp({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
  with app.app_context():
    db.create_all()
    yield app
    db.drop_all()


@pytest.fixture
def sharedSong(app):
  """Create a sharer, a friend, and a song shared by the sharer."""
  with app.app_context():
    sharer = User(username="sharer", email="sharer@cloudream.sw")
    friend = User(username="friend", email="friend@cloudream.sw")
    db.session.add_all([sharer, friend])
    db.session.flush()

    song = Song(title="Test Track", artist="Test Artist", sharedBy=sharer.id)
    db.session.add(song)
    db.session.commit()

    yield {"sharer": sharer, "friend": friend, "song": song}


def test_ratingBySomeoneElseNotifiesSharer(app, sharedSong):
  """
  Rating a song you didn't share should notify the original sharer,
  the same way adding it to a playlist does.
  """
  with app.app_context():
    sharer = sharedSong["sharer"]
    friend = sharedSong["friend"]
    song = sharedSong["song"]

    rateSong(friend.id, song.id, 5)

    notifications = db.session.query(Notification).filter_by(userId=sharer.id).all()
    assert len(notifications) == 1
    assert notifications[0].notificationType == "songRated"


def test_ratingOwnSongDoesNotNotifySelf(app, sharedSong):
  """Rating your own shared song should not create a self-notification."""
  with app.app_context():
    sharer = sharedSong["sharer"]
    song = sharedSong["song"]

    rateSong(sharer.id, song.id, 4)

    notifications = db.session.query(Notification).filter_by(userId=sharer.id).all()
    assert len(notifications) == 0