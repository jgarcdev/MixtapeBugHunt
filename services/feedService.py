"""
services/feed_service.py — Mixtape

Handles the "Friends Listening Now" feed and activity feed logic.
"""

from datetime import datetime, timedelta, timezone
from typing import Any
from sqlalchemy import desc
from app import db
from models import User, Song, ListeningEvent


RECENT_THRESHOLD = timedelta(minutes=30)


def getFriendsListeningNow(userId: str) -> list[dict[str, Any]]:
  """
  Return a list of friends who have listened to something recently,
  along with the song they were listening to.

  Args:
    userId: The ID of the current user.

  Returns:
    A list of dicts, each with 'friend', 'song', and 'listenedAt' keys,
    ordered by most recent first.
  """
  user = db.session.get(User, userId)
  if not user: raise ValueError(f"User {userId} not found")

  cutoff = datetime.now(timezone.utc) - RECENT_THRESHOLD
  friendIds = [f.id for f in user.friends]

  if not friendIds: return []

  recentEvents = (
    db.session.query(ListeningEvent)
      .filter(ListeningEvent.userId.in_(friendIds), ListeningEvent.listenedAt >= cutoff)
      .order_by(desc(ListeningEvent.listenedAt))
      .all()
  )

  # Deduplicate: only show the most recent song per friend
  seenFriends = set()
  result:list[dict[str,Any]] = []
  for event in recentEvents:
    if event.userId not in seenFriends:
      seenFriends.add(event.userId)
      friend = db.session.get(User, event.userId)
      song = db.session.get(Song, event.songId)
      result.append({
        "friend": friend.to_dict(),
        "song": song.to_dict(),
        "listenedAt": event.listenedAt.isoformat()
      })

  return result


def getActivityFeed(userId: str, limit: int = 20) -> list[dict]:
  """
  Return a general activity feed of recent listening events from all friends.

  Unlike getFriendsListeningNow, this is not filtered by recency —
  it returns the most recent N events regardless of when they happened.

  Args:
    userId: The ID of the current user.
    limit: Maximum number of events to return.

  Returns:
    A list of activity dicts ordered by most recent first.
  """
  user = db.session.get(User, userId)
  if not user: raise ValueError(f"User {userId} not found")

  friendIds = [f.id for f in user.friends]
  if not friendIds: return []

  events = (
    db.session.query(ListeningEvent)
      .filter(ListeningEvent.userId.in_(friendIds))
      .order_by(desc(ListeningEvent.listenedAt))
      .limit(limit)
      .all()
  )

  result = []
  for event in events:
    friend = db.session.get(User, event.userId)
    song = db.session.get(Song, event.songId)
    result.append({
      "friend": friend.to_dict(),
      "song": song.to_dict(),
      "listenedAt": event.listenedAt.isoformat()
    })

  return result