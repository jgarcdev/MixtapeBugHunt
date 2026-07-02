# Submission

## AI Usage

Usage 1:

I used Claude to help with exposing bug 3 (the song duplication in search). On inspection of the relevant function,
  it explained that the code was already deduplicating the results, so the bug was not even there. 
  It then explained how to introduce the bug by modifying the SQL statement to remove the deduplication. 
  I verified this by running the test case and seeing that it failed with duplicates, aka the bug existed. 
  I then added the the method that would fix the bug (adding a `unique()` to the SQL statement) and verified that the test case passed.

Usage 2:

As I was trying to debug bug 5 (last piece not showing up) by doing http requests, I was getting an exception that was 
  preventing me from seeing the issue. I asked Claude to help me understand the exception and what the fix would be. 
  It explained that there was some data that was missing and the ORM did not populate it, leading to an
  `IntegrityError (NOT NULL contstrained failed)`. It then provided a fix. I verified that the fix worked by running the http request of
  `POST {{host}}/playlists/{{playlistId}}/songs` and the seeding to confirm that it still worked (on adding a song to the playlist).
  I then continued to debug bug 5.


## Codebase Map

### The pieces and what each one does

`app.py`: Flask application factory. `createApp()` builds the app, wires up the
SQLite database (`mixtape.db`) via `flask_sqlalchemy`, registers the four route
blueprints under their URL prefixes (`/songs`, `/playlists`, `/users`, `/feed`), and
calls `db.create_all()`. `db` is defined here and imported everywhere else.


`models.py`: Defines all SQLAlchemy models plus three association tables:
- `User`: has a `listeningStreak` and `lastListenedAt`, and a self-referential many-to-many `friends` relationship through the `friendships` table.
- `Song`: shared by a user (`sharedBy` FK), has `tags` (many-to-many via `songTags`), `ratings`, and `listeningEvents`.
- `Tag`, `ListeningEvent`, `Rating` (unique per user and song), `Playlist`, `Notification`.
- Association tables: `friendships` (symmetric, stored as two rows per pair),
  `songTags` (song to and from tag), and `playlistEntries` where it is a join table that carries an explicit `position` column,
  so a playlist's songs have an ordered position, not just insertion order. It also records `addedBy` and `addedAt`.

`routes/`: Thin HTTP layer where each route parses the request, calls exactly one service
function, and formats the JSON response (catching `ValueError` to 400/404).
- `songs.py`: `/songs/search`, `/songs/<id>`, `/songs/<id>/rate`, `/songs/<id>/listen`.
- `playlists.py`: create playlist, get metadata, get songs, add song.
- `users.py`: user profile, `/streak`, `/notifications`, mark-notification-read.
- `feed.py`: `/feed/<id>/listening-now` and `/feed/<id>/activity`.

`services/`: Where all business logic (and all five bugs) live:
- `streakService.py`: `recordListeningEvent()` logs a listen and calls `updateListeningStreak()`,
  which increments/resets the streak based on calendar days.
- `feedService.py`: `getFriendsListeningNow()` (recent events within a threshold, deduped to one song per friend)
  and `getActivityFeed()` (latest N events, unfiltered).
- `searchService.py`: `searchSongs()` matches title/artist with `ilike` and joins tags.
- `notificationService.py`: `createNotification()`, `addToPlaylist()` (adds song and notifies the sharer),
  `rateSong()`, `getNotifications()`, `markAsRead()`.
- `playlistService.py`: `createPlaylist()`, `getPlaylistSongs()` (ordered by position), `getPlaylist()`, `getUserPlaylists()`.

`seedData.py`: Drops and recreates the DB, then inserts 5 users with friendships,
25 songs (deliberately some with 0, 1, and 3+ tags to expose the search bug), 3 playlists,
recent + old listening events, streaks, and a sample "added to playlist" notification.

`tests/`: `test_streaks.py`, `test_search.py`, `test_playlists.py`, `test_notifications.py`.

### Data flow trace — a user rates a song

1. Client sends `POST /songs/<songId>/rate` with JSON `{userId, score}`.
2. `routes/songs.py::rate()` parses `userId`/`score`, validates they exist, and calls
   `notificationService.rateSong(userId, songId, int(score))`.
3. `rateSong()` validates the score range (1–5), loads the `Song` and `User`,
  then either updates the caller's existing `Rating` row or inserts a new one, and commits.
4. The route serializes the `Rating` with `to_dict()` and returns `201`.

Data flow trace: a friend adds your song to a playlist (`POST /playlists/<id>/songs` to `routes/playlists.py::addSong()` to
`notificationService.addToPlaylist()`) which appends the song to `playlist.songs` and, if
the adder isn't the original sharer, calls `createNotification()` to create a `songAddedToPlaylist` row for `song.sharedBy`.

### Patterns Noticed

- **Route to single service call**: Every route delegates immediately to one service function.
  Routes only do parsing and response formatting.
- **`ValueError` for "not found"/"bad input"**: Services raise `ValueError`, routes catch it and map to 400 (write ops) or 404 (reads).
- **Ordering is explicit, not implicit**: Playlist order comes from
  `playlistEntries.position` and not row insertion order.

## Regression Test

[`tests/test_notifications.py`](tests/test_notifications.py) covers **Bug 4** (missing
notification when a friend rates your song). Bugs 1, 3, and 5 already had regression
tests provided (`test_streakIncrementsOnSunday` in
`tests/test_streaks.py`, `test_searchReturnsNoDuplicatesMultiTagSong` in
`tests/test_search.py`, and `test_playlistReturnsAllSongs` in `tests/test_playlists.py`),
so `test_notifications.py` fills the gap where there was no test file exercising
`notificationService.py` at all.

- `test_ratingBySomeoneElseNotifiesSharer` rates a song as a user other than the sharer
  and asserts exactly one `songRated` notification is created for the sharer.
- `test_ratingYourOwnSongDoesNotNotifyYourself` rates own shared song and asserts no
  notification is created.

I confirmed this test would have caught the bug by checking it out against the pre-fix
version of `services/notificationService.py`. With the notification block removed from `rateSong()`,`test_ratingBySomeoneElseNotifiesSharer` fails with `assert 0 == 1` (no notification created).
Against the current, fixed code, both tests pass along with the rest of the testcases.

## Bug Map

### Bug 1 - My listening streak keeps resetting
- **Reproducibility**: Set the date to Sunday, with a streak greater than 1, and listen to a song. The streak resets to 1 instead of incrementing.
- **Root cause finding**: Ran the test case `test_streakIncrementsOnSunday()` and saw the streak reset instead of incrementing.
- **Root cause**: When checking if the last listened date was yesterday, the code made the week reset guard as Sunday (6) with `today.weekday() != 6`.
  On the preconditions of last listened of 1 and today as Sunday, the guard was false (with an AND boolean logic) and the next case handling performed `user.listeningStreak = 1`.
- **Fix and side-effect check**: Remove the guard. This fixes it as the only condition to reset is when more than one day has passed. This instance (more than one day passing) is handled by the inverse condition of `daysSinceLast == 1`. In such case, `daysSinceLast != 1`, so the case passes through to the else statement and resets the streak to 1. Remaining streak logic/cases was checked to ensure no side-effects.

### Bug 2 - Friends Listening Now shows people from yesterday
- **Reproducibility**: On the precondition that at least a friend listened within the last 24 hours (but not strictly within the last 30 minutes), request `GET /feed/<userId>/listening-now`. The friend shows up in the response.
- **Root cause finding**: Since the functionality affected is listening-now, I went to look at the `feedService.getFriendsListeningNow()` function. I analyzed the function and saw that a cutoff was defined based on `RECENT_THRESHOLD`, which I saw it was set to 24 hours.
I also used print statements on `seedData` to see which events were being created and indicating whether they were recent or older.
- **Root cause**: The time threshold was set to 24 hours (a day).
- **Fix and side-effect check**: Change the threshold to 30 minutes. This fixes the issue as listening-now is defined as listening within the last 30 minutes.

### Bug 3 - The same song keeps showing up twice in search
> Note: The provided code did not have the bug due to how the SQL statement/execution was written. It auto-deduplicated the results.
> The code was first modified to show the bug, the modified to "fix" the bug.

- **Reproducibility**: On the precondition that a song has more than one tag, search for the song. The song shows up the number of times as the number of tags it has.
- **Root cause finding**: I looked at the `searchSongs()` function since that is the core of its functionality. I went through the SQL statement 
and saw that join was not distinct under the cases where multiple entries existed due to the tags.
- **Root cause**: The SQL statement was not returning distinct results from the join.
- **Fix and side-effect check**: Add a `unique()` to the SQL statement to ensure that the results are distinct. This fixes the issue of duplicate songs showing up in search results by ensuring that no other results are returned for the same song.

### Bug 4 - I got notified when a friend added my song to a playlist but not when they rated it
- **Reproducibility**: Under the precondition that a friend has shared a song, have the friend rate the song (sending a `POST /songs/<songId>/rate` request). The sharer does not receive a notification. Compare this to the case where the friend adds the song to a playlist (sending a `POST /playlists/<playlistId>/songs` request). The sharer does receive a notification.
- **Root cause finding**: Since the issue was with the notification, I went to look at the `notificationService.rateSong()` function. I analyzed the function and saw that there was no notification creation when the rater is not the sharer of the song.
For the `addToPlaylist()` function, there was a notification creation (as indicated by the bug description).
- **Root cause**: Missing notification creation in `notificationService.rateSong()` when the rater is not the sharer of the song.
- **Fix and side-effect check**: The fix was to add a notification creation in `notificationService.rateSong()` when the rater is not the sharer of the song. I checked `addToPlaylist()` to confirm the new notification followed the same pattern (same `createNotification()` call shape, same "skip if actor is the sharer" guard) so the two notification types stay consistent. See [Regression Test](#regression-test) for the test covering this fix.

### Bug 5 - The last song in a playlist never shows up
<!-- Doing http request gave exeception, needed to fix that exception to properly see the issue -->
- **Reproducibility**: Create a playlist with at least 2 pieces. Retrieve the entries with `GET /playlists/<id>/songs`. The last song in the playlist is missing from the response.
- **Root cause finding**: Since the issue was with the playlist, I went to look at the `playlistService.getPlaylistSongs()` function.
I analyzed the function and saw that the function was returning a list comprehension over `songs[:-1]`, which indicates a slice excluding the last item.
- **Root cause**: The function `getPlaylistSongs()` was slicing the list of songs to exclude the last song, which caused the last song to never show up in the response.
- **Fix and side-effect check**: The fix was to remove the slicing and return the full list of songs.

## Log

![Git Log](./gitLog.png)