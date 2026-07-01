"""routes/songs.py — Mixtape song routes"""

from flask import Blueprint, request, jsonify
from services.searchService import searchSongs, getSong
from services.notificationService import rateSong
from services.streakService import recordListeningEvent

songsBp = Blueprint("songs", __name__)


@songsBp.route("/search")
def search():
  query = request.args.get("q", "")
  if not query: return jsonify({"error": "Query parameter 'q' is required"}), 400
  results = searchSongs(query)

  return jsonify({"results": results, "count": len(results)})


@songsBp.route("/<songId>")
def getSongDetail(songId):
  try:
    song = getSong(songId)
    return jsonify(song)
  except ValueError as e:
    return jsonify({"error": str(e)}), 404


@songsBp.route("/<songId>/rate", methods=["POST"])
def rate(songId):
  data = request.get_json()
  userId = data.get("userId")
  score = data.get("score")
  if not userId or score is None: return jsonify({"error": "userId and score are required"}), 400
  try:
    rating = rateSong(userId, songId, int(score))
    return jsonify(rating.to_dict()), 201
  except ValueError as e:
    return jsonify({"error": str(e)}), 400


@songsBp.route("/<songId>/listen", methods=["POST"])
def listen(songId):
  data = request.get_json()
  userId = data.get("userId")
  if not userId: return jsonify({"error": "userId is required"}), 400
  try:
    event = recordListeningEvent(userId, songId)
    return jsonify(event.to_dict()), 201
  except ValueError as e:
    return jsonify({"error": str(e)}), 400