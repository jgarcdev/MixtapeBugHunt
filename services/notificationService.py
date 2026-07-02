"""
services/notification_service.py — Mixtape

Handles creating and retrieving notifications.
Notifications are generated when friends interact with a user's shared songs.
"""

from app import db
from models import Notification, Song, User, Rating, playlistEntries
from sqlalchemy import desc, func


def createNotification(userId: str, notificationType: str, body: str) -> Notification:
  """
  Create a notification for a user.

  Args:
    userId: The ID of the user who should receive the notification.
    notificationType: A short type string, e.g. 'songAddedToPlaylist' or 'songRated'.
    body: The human-readable notification message.

  Returns:
    The created Notification instance.
  """
  notification = Notification(userId=userId, notificationType=notificationType, body=body)
  db.session.add(notification)
  db.session.commit()

  return notification


def addToPlaylist(playlistId: str, songId: str, addedByUserId: str) -> None:
  """
  Record that a user added a song to a playlist, and notify the song's sharer.

  Args:
    playlistId: The ID of the playlist.
    songId: The ID of the song being added.
    addedByUserId: The ID of the user who added the song.
  """
  from models import Playlist
  from services.playlistService import getPlaylistSongs

  song = db.session.get(Song, songId)
  if not song:raise ValueError(f"Song {songId} not found")

  adder = db.session.get(User, addedByUserId)
  if not adder: raise ValueError(f"User {addedByUserId} not found")

  playlist = db.session.get(Playlist, playlistId)
  if not playlist: raise ValueError(f"Playlist {playlistId} not found")

  # Add the song to the playlist
  if song not in playlist.songs:
    nextPosition = db.session.query(func.coalesce(func.max(playlistEntries.c.position), 0)).filter(
      playlistEntries.c.playlistId == playlistId
    ).scalar() + 1
    db.session.execute(
      playlistEntries.insert().values(
        playlistId=playlistId,
        songId=songId,
        position=nextPosition,
        addedBy=addedByUserId,
      )
    )
    db.session.commit()

  # Notify the person who originally shared the song (if it wasn't them who added it)
  if song.sharedBy != addedByUserId:
    createNotification(
      userId=song.sharedBy,
      notificationType="songAddedToPlaylist",
      body=f"{adder.username} added your song '{song.title}' to the playlist '{playlist.name}'."
    )


def rateSong(userId: str, songId: str, score: int) -> Rating:
  """
  Save a user's rating for a song.

  Args:
    userId: The ID of the user submitting the rating.
    songId: The ID of the song being rated.
    score: An integer from 1 to 5.

  Returns:
    The created or updated Rating instance.
  """
  if score < 1 or score > 5: raise ValueError("Score must be between 1 and 5")

  song = db.session.get(Song, songId)
  if not song: raise ValueError(f"Song {songId} not found")

  rater = db.session.get(User, userId)
  if not rater: raise ValueError(f"User {userId} not found")

  # Check if the user has already rated this song
  existing = db.session.query(Rating).filter_by(userId=userId, songId=songId).first()

  if existing:
    existing.score = score
    rating = existing
  else:
    rating = Rating(userId=userId, songId=songId, score=score)
    db.session.add(rating)

  db.session.commit()

  # Also need to notify the person who shared the song (if it wasn't them who rated it)
  if song.sharedBy != userId:
    createNotification(
      userId=song.sharedBy,
      notificationType="songRated",
      body=f"{rater.username} rated your song '{song.title}' {score}/5."
    )

  return rating


def getNotifications(userId: str, unreadOnly: bool = False) -> list[dict]:
  """
  Retrieve notifications for a user.

  Args:
    userId: The ID of the user.
    unreadOnly: If True, return only unread notifications.

  Returns:
    A list of notification dicts, ordered by most recent first.
  """
  query = db.session.query(Notification).filter_by(userId=userId)
  if unreadOnly: query = query.filter_by(read=False)
  notifications = query.order_by(desc(Notification.createdAt)).all()

  return [n.to_dict() for n in notifications]


def markAsRead(notificationId: str) -> None:
  """
  Mark a notification as read.

  Args:
    notificationId: The ID of the notification to mark read.
  """
  notification = db.session.get(Notification, notificationId)
  if not notification: raise ValueError(f"Notification {notificationId} not found")
  notification.read = True
  db.session.commit()