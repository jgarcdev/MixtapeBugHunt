"""
services/streak_service.py — Mixtape

Handles listening streak logic for users.
A streak increments when a user listens on consecutive calendar days.
It resets to 1 if a day is skipped.
"""

from datetime import datetime, timezone
from app import db
from models import User, ListeningEvent


def recordListeningEvent(userId: str, songId: str) -> ListeningEvent:
  """
  Record that a user listened to a song and update their streak.

  Args:
    userId: The ID of the user who listened.
    songId: The ID of the song that was listened to.

  Returns:
    The created ListeningEvent.
  """
  user = db.session.get(User, userId)
  if not user: raise ValueError(f"User {userId} not found")

  now = datetime.now(timezone.utc)

  # Create the listening event
  event = ListeningEvent(userId=userId, songId=songId, listenedAt=now)
  db.session.add(event)

  # Update the streak
  updateListeningStreak(user, now)

  db.session.commit()

  return event


def updateListeningStreak(user: User, now: datetime) -> None:
  """
  Update a user's listening streak based on their last listening date.

  Streak rules:
  - If the user hasn't listened before: streak starts at 1.
  - If the user already listened today: no change.
  - If the user listened yesterday: streak increments by 1.
  - If more than one day has passed: streak resets to 1.

  Args:
    user: The User model instance to update.
    now: The current datetime (UTC).
  """
  today = now.date()

  if user.lastListenedAt is None:
    # First streak rule
    user.listeningStreak = 1
    user.lastListenedAt = now
    return

  lastListened = user.lastListenedAt
  if lastListened.tzinfo is None: lastListened = lastListened.replace(tzinfo=timezone.utc)

  lastDate = lastListened.date()
  daysSinceLast = (today - lastDate).days

  if daysSinceLast == 0:
    # Already updated today - no change needed
    # Second streak rule
    return
  elif daysSinceLast == 1: user.listeningStreak += 1 # Third streak rule
  else: user.listeningStreak = 1 # Fourth streak rule

  user.lastListenedAt = now


def getStreak(userId: str) -> int:
  """
  Get the current listening streak for a user.

  Args:
    userId: The ID of the user.

  Returns:
    The user's current listening streak as an integer.
  """
  user = db.session.get(User, userId)
  if not user: raise ValueError(f"User {userId} not found")

  return user.listeningStreak