"""
models.py — Mixtape

SQLAlchemy models for all database entities.
"""

import uuid
from datetime import datetime, timezone
from app import db


def generateUuid(): return str(uuid.uuid4())


# Association table for User friendships (many-to-many, symmetric)
friendships = db.Table(
  "friendships",
  db.Column("userId", db.String(36), db.ForeignKey("user.id"), primary_key=True),
  db.Column("friendId", db.String(36), db.ForeignKey("user.id"), primary_key=True),
)

# Association table for Song tags (many-to-many)
songTags = db.Table(
  "songTags",
  db.Column("songId", db.String(36), db.ForeignKey("song.id"), primary_key=True),
  db.Column("tagId", db.String(36), db.ForeignKey("tag.id"), primary_key=True),
)

# Association table for Playlist songs (many-to-many with ordering)
playlistEntries = db.Table(
  "playlistEntries",
  db.Column("playlistId", db.String(36), db.ForeignKey("playlist.id"), primary_key=True),
  db.Column("songId", db.String(36), db.ForeignKey("song.id"), primary_key=True),
  db.Column("position", db.Integer, nullable=False),
  db.Column("addedBy", db.String(36), db.ForeignKey("user.id"), nullable=False),
  db.Column("addedAt", db.DateTime, default=lambda: datetime.now(timezone.utc)),
)


class User(db.Model):
  id:str = db.Column(db.String(36), primary_key=True, default=generateUuid)
  username:str = db.Column(db.String(64), unique=True, nullable=False)
  email:str = db.Column(db.String(120), unique=True, nullable=False)
  listeningStreak:int = db.Column(db.Integer, default=0)
  lastListenedAt:datetime = db.Column(db.DateTime, nullable=True)
  createdAt:datetime = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

  # Relationships
  sharedSongs = db.relationship("Song", backref="sharedByUser", lazy=True)
  ratings = db.relationship("Rating", backref="rater", lazy=True)
  listeningEvents = db.relationship("ListeningEvent", backref="listener", lazy=True)
  notifications = db.relationship("Notification", backref="recipient", lazy=True)
  playlists = db.relationship("Playlist", backref="creator", lazy=True)
  friends = db.relationship(
    "User",
    secondary=friendships,
    primaryjoin=(friendships.c.userId == id),
    secondaryjoin=(friendships.c.friendId == id),
    lazy="dynamic",
  )

  def to_dict(self):
    return {
      "id": self.id,
      "username": self.username,
      "listeningStreak": self.listeningStreak,
      "lastListenedAt": self.lastListenedAt.isoformat() if self.lastListenedAt else None,
    }


class Tag(db.Model):
  id:str = db.Column(db.String(36), primary_key=True, default=generateUuid)
  name:str = db.Column(db.String(64), unique=True, nullable=False)


class Song(db.Model):
  id:str = db.Column(db.String(36), primary_key=True, default=generateUuid)
  title:str = db.Column(db.String(200), nullable=False)
  artist:str = db.Column(db.String(200), nullable=False)
  album:str = db.Column(db.String(200), nullable=True)
  genre:str = db.Column(db.String(100), nullable=True)
  sharedBy:str = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
  sharedAt:datetime = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
  shareNote:str = db.Column(db.Text, nullable=True)

  # Relationships
  ratings = db.relationship("Rating", backref="song", lazy=True)
  listeningEvents = db.relationship("ListeningEvent", backref="song", lazy=True)
  tags = db.relationship("Tag", secondary=songTags, lazy="subquery")

  def to_dict(self):
    return {
      "id": self.id,
      "title": self.title,
      "artist": self.artist,
      "album": self.album,
      "genre": self.genre,
      "sharedBy": self.sharedBy,
      "sharedAt": self.sharedAt.isoformat(),
      "shareNote": self.shareNote,
      "tags": [tag.name for tag in self.tags],
    }


class ListeningEvent(db.Model):
  id:str = db.Column(db.String(36), primary_key=True, default=generateUuid)
  userId:str = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
  songId:str = db.Column(db.String(36), db.ForeignKey("song.id"), nullable=False)
  listenedAt:datetime = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

  def to_dict(self):
    return {
      "id": self.id,
      "userId": self.userId,
      "songId": self.songId,
      "listenedAt": self.listenedAt.isoformat(),
    }


class Rating(db.Model):
  id:str = db.Column(db.String(36), primary_key=True, default=generateUuid)
  userId:str = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
  songId:str = db.Column(db.String(36), db.ForeignKey("song.id"), nullable=False)
  score:int = db.Column(db.Integer, nullable=False)  # 1–5
  ratedAt:datetime = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

  __table_args__ = (
    db.UniqueConstraint("userId", "songId", name="uniqueUserSongRating"),
  )

  def to_dict(self):
    return {
      "id": self.id,
      "userId": self.userId,
      "songId": self.songId,
      "score": self.score,
      "ratedAt": self.ratedAt.isoformat(),
    }


class Playlist(db.Model):
  id:str = db.Column(db.String(36), primary_key=True, default=generateUuid)
  name:str = db.Column(db.String(200), nullable=False)
  createdBy:str = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
  createdAt:datetime = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
  isCollaborative:bool = db.Column(db.Boolean, default=True)

  songs = db.relationship("Song", secondary=playlistEntries, lazy="subquery")

  def to_dict(self):
    return {
      "id": self.id,
      "name": self.name,
      "createdBy": self.createdBy,
      "createdAt": self.createdAt.isoformat(),
      "isCollaborative": self.isCollaborative,
    }


class Notification(db.Model):
  id:str = db.Column(db.String(36), primary_key=True, default=generateUuid)
  userId:str = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
  notificationType:str = db.Column(db.String(64), nullable=False)
  body:str = db.Column(db.Text, nullable=False)
  createdAt:datetime = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
  read:bool = db.Column(db.Boolean, default=False)

  def to_dict(self):
    return {
      "id": self.id,
      "userId": self.userId,
      "type": self.notificationType,
      "body": self.body,
      "createdAt": self.createdAt.isoformat(),
      "read": self.read,
    }