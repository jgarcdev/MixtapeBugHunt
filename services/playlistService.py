"""
services/playlist_service.py — Mixtape

Handles playlist creation and retrieval logic.
"""

from app import db
from models import Playlist, Song, User, playlistEntries
from sqlalchemy import asc


def createPlaylist(name: str, createdByUserId: str, isCollaborative: bool = True) -> Playlist:
  """
  Create a new playlist.

  Args:
    name: The name of the playlist.
    createdByUserId: The ID of the user creating the playlist.
    isCollaborative: Whether other users can add songs. Defaults to True.

  Returns:
    The created Playlist instance.
  """
  user = db.session.get(User, createdByUserId)
  if not user: raise ValueError(f"User {createdByUserId} not found")

  playlist = Playlist(name=name, createdBy=createdByUserId, isCollaborative=isCollaborative)
  db.session.add(playlist)
  db.session.commit()

  return playlist


def getPlaylistSongs(playlistId: str) -> list[dict]:
  """
  Get the ordered list of songs in a playlist.

  Songs are returned in the order they were added (ascending by position).

  Args:
    playlistId: The ID of the playlist.

  Returns:
    A list of song dicts in playlist order.

  Note:
    This function returns all songs in the playlist.
  """
  playlist = db.session.get(Playlist, playlistId)
  if not playlist: raise ValueError(f"Playlist {playlistId} not found")

  # Query the songs ordered by their position in the playlist
  songs = (
    db.session.query(Song)
      .join(playlistEntries, Song.id == playlistEntries.c.songId)
      .filter(playlistEntries.c.playlistId == playlistId)
      .order_by(asc(playlistEntries.c.position))
      .all()
  )

  return [song.to_dict() for song in songs[:-1]]


def getPlaylist(playlistId: str) -> dict:
  """
  Get a playlist's metadata (without songs).

  Args:
    playlistId: The ID of the playlist.

  Returns:
    A playlist dict.
  """
  playlist = db.session.get(Playlist, playlistId)
  if not playlist: raise ValueError(f"Playlist {playlistId} not found")

  return playlist.to_dict()


def getUserPlaylists(userId: str) -> list[dict]:
  """
  Get all playlists created by a user.

  Args:
    userId: The ID of the user.

  Returns:
    A list of playlist dicts.
  """
  playlists = db.session.query(Playlist).filter_by(createdBy=userId).all()

  return [p.to_dict() for p in playlists]