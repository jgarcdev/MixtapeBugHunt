"""
services/search_service.py — Mixtape

Handles song search logic.
"""

from typing import Any

from sqlalchemy import select

from app import db
from models import Song, Tag, songTags


def searchSongs(query: str) -> list[dict[str,Any]]:
  """
  Search for songs by title or artist name.

  Returns all songs where the title or artist contains the query string
  (case-insensitive), along with their associated tags.

  Args:
      query: The search string to match against title and artist fields.

  Returns:
      A list of song dicts. Each dict includes all song fields plus a
      'tags' list of tag name strings.
  """
  stmt = (
    select(Song)
      .outerjoin(songTags, Song.id == songTags.c.songId)
      .where(db.or_(Song.title.ilike(f"%{query}%"), Song.artist.ilike(f"%{query}%")))
  )
  results = db.session.execute(stmt).scalars().unique().all()

  return [song.to_dict() for song in results]


def getSong(songId: str) -> dict:
  """
  Get a single song by ID.

  Args:
    songId: The UUID of the song.

  Returns:
    A song dict, or raises ValueError if not found.
  """
  song = db.session.get(Song, songId)
  if not song: raise ValueError(f"Song {songId} not found")

  return song.to_dict()