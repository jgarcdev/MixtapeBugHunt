"""routes/feed.py — Mixtape feed routes"""

from flask import Blueprint, jsonify
from services.feedService import getFriendsListeningNow, getActivityFeed

feedBp = Blueprint("feed", __name__)


@feedBp.route("/<userId>/listening-now")
def listeningNow(userId):
  try:
    feed = getFriendsListeningNow(userId)
    return jsonify({"feed": feed, "count": len(feed)})
  except ValueError as e:
    return jsonify({"error": str(e)}), 404


@feedBp.route("/<userId>/activity")
def activity(userId):
  try:
    feed = getActivityFeed(userId)
    return jsonify({"feed": feed, "count": len(feed)})
  except ValueError as e:
    return jsonify({"error": str(e)}), 404