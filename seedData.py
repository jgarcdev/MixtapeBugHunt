"""
seed_data.py — Mixtape

Populates the database with realistic test data.
Run with: python seed_data.py

This script creates:
- 5 users with established friendships
- 25 songs with varying tag counts (0, 1, and 3+ tags)
- 3 playlists with 5-10 songs each
- Listening events spanning the past 2 weeks (including recent ones)
- Existing streaks for some users
- Existing playlist-add notifications
"""

from datetime import datetime, timedelta, timezone
from app import createApp, db
from models import User, Song, Tag, Playlist, ListeningEvent, Rating, Notification, songTags, playlistEntries, friendships


def seed():
  app = createApp()
  with app.app_context():
    db.drop_all()
    db.create_all()

    now = datetime.now(timezone.utc)

    # --- Users ---
    users = [
      User(username="nova",    email="nova@mixtape.app",    listeningStreak=7),
      User(username="darius",  email="darius@mixtape.app",  listeningStreak=3),
      User(username="simone",  email="simone@mixtape.app",  listeningStreak=0),
      User(username="kenji",   email="kenji@mixtape.app",   listeningStreak=12),
      User(username="aaliya",  email="aaliya@mixtape.app",  listeningStreak=1),
    ]
    db.session.add_all(users)
    db.session.flush()

    # Establish friendships (bidirectional)
    def addFriendship(u1, u2):
      db.session.execute(friendships.insert().values(userId=u1.id, friendId=u2.id))
      db.session.execute(friendships.insert().values(userId=u2.id, friendId=u1.id))

    addFriendship(users[0], users[1])  # nova <-> darius
    addFriendship(users[0], users[2])  # nova <-> simone
    addFriendship(users[0], users[3])  # nova <-> kenji
    addFriendship(users[1], users[2])  # darius <-> simone
    addFriendship(users[3], users[4])  # kenji <-> aaliya

    # --- Tags ---
    tagNames = ["rap", "hip-hop", "boom bap", "r&b", "indie", "lo-fi", "jazz", "soul", "electronic", "afrobeats"]
    tags = {name: Tag(name=name) for name in tagNames}
    db.session.add_all(tags.values())
    db.session.flush()

    # --- Songs ---
    # Songs with 0 tags
    songDataNoTags = [
      ("Midnight Drive",    "The Wanderers",    "indie rock"),
      ("Still Waters",      "Elara Moon",       "ambient"),
      ("First Light",       "Coastal Highway",  "indie"),
    ]
    # Songs with 1 tag
    songDataOneTag = [
      ("Block Party",        "Street Collective", "hip-hop",  ["hip-hop"]),
      ("Late Night Session", "Nova Blix",         "lo-fi",    ["lo-fi"]),
      ("Golden Hour",        "Solange K",         "r&b",      ["r&b"]),
      ("Free Throws",        "Hoop Dreams",       "rap",      ["rap"]),
      ("Soft Landing",       "Elara Moon",        "indie",    ["indie"]),
    ]
    # Songs with 3+ tags — these are the ones that expose Issue #3
    songDataMultiTags = [
      ("Crown Heights Anthem", "Borough Kings",     "rap",      ["rap", "hip-hop", "boom bap"]),
      ("Harlem Renaissance",   "Uptown Collective", "hip-hop",  ["rap", "hip-hop", "soul"]),
      ("After Hours",          "Night City",        "r&b",      ["r&b", "soul", "jazz"]),
      ("Lagos to London",      "Afrowave",          "afrobeats", ["afrobeats", "electronic", "r&b"]),
      ("Frequencies",          "Static Era",        "electronic", ["electronic", "lo-fi", "indie"]),
    ]

    allSongs:list[tuple[Song,list[str]]] = []

    for title, artist, genre in songDataNoTags:
      s = Song(title=title, artist=artist, genre=genre, sharedBy=users[0].id, sharedAt=now - timedelta(days=5))
      db.session.add(s)
      allSongs.append((s, []))

    for title, artist, genre, tagList in songDataOneTag:
      s = Song(title=title, artist=artist, genre=genre, sharedBy=users[1].id, sharedAt=now - timedelta(days=3))
      db.session.add(s)
      allSongs.append((s, tagList))

    for title, artist, genre, tagList in songDataMultiTags:
      s = Song(title=title, artist=artist, genre=genre, sharedBy=users[2].id, sharedAt=now - timedelta(days=1))
      db.session.add(s)
      allSongs.append((s, tagList))

    db.session.flush()

    for song, tagList in allSongs:
      for tagName in tagList:
        db.session.execute(songTags.insert().values(songId=song.id, tagId=tags[tagName].id))

    # --- Listening Events ---
    # Recent events (within the past 30 minutes) — should appear in "listening now"
    recentSongs = [s for s, _ in allSongs[:3]]
    for i, song in enumerate(recentSongs):
      event = ListeningEvent(userId=users[i + 1].id, songId=song.id, listenedAt=now - timedelta(minutes=10 + i * 5))
      db.session.add(event)

    # Older events (1–14 days ago) — should NOT appear in "listening now" after fix
    for i in range(8):
      song = allSongs[i % len(allSongs)][0]
      user = users[i % len(users)]
      event = ListeningEvent(userId=user.id, songId=song.id, listenedAt=now - timedelta(hours=2 + i * 8))
      db.session.add(event)

    # Set lastListenedAt for streak users
    users[0].lastListenedAt = now - timedelta(hours=1)   # nova: listened today
    users[1].lastListenedAt = now - timedelta(days=1)    # darius: listened yesterday
    users[3].lastListenedAt = now - timedelta(hours=3)   # kenji: listened today

    # --- Playlists ---
    playlists = [
      Playlist(name="Late Night Vibes", createdBy=users[0].id),
      Playlist(name="Friday Energy", createdBy=users[1].id),
      Playlist(name="Study Mode", createdBy=users[3].id)
    ]
    db.session.add_all(playlists)
    db.session.flush()

    # Populate playlists with 5-7 songs
    playlistSongSets = [
      [s for s, _ in allSongs[:7]],
      [s for s, _ in allSongs[3:10]],
      [s for s, _ in allSongs[5:12]]
    ]

    for playlist, song_set in zip(playlists, playlistSongSets):
      for i, song in enumerate(song_set):
        db.session.execute(
          playlistEntries.insert().values(
            playlistId=playlist.id,
            songId=song.id,
            position=i + 1,
            addedBy=playlist.createdBy,
            addedAt=now - timedelta(days=2)
          )
        )

    # --- Notifications ---
    # Create some working "song added to playlist" notifications
    # so students can see the correct pattern when investigating Issue #4
    existing_song = allSongs[0][0]
    adder = users[1]
    playlist = playlists[0]
    notification = Notification(
      userId=users[0].id,
      notificationType="songAddedToPlaylist",
      body=f"{adder.username} added your song '{existing_song.title}' to the playlist '{playlist.name}'."
    )
    db.session.add(notification)

    db.session.commit()
    print("Seed data created successfully.")
    print(f"  Users: {len(users)}")
    print(f"  Songs: {len(allSongs)}")
    print(f"  Playlists: {len(playlists)}")
    print(f"  Tags: {len(tags)}")


if __name__ == "__main__":
  seed()