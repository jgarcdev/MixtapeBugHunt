"""routes/users.py — Mixtape user routes"""

from flask import Blueprint, request, jsonify
from app import db
from models import User
from services.streakService import getStreak
from services.notificationService import getNotifications, markAsRead

usersBp = Blueprint("users", __name__)


@usersBp.route("/<userId>")
def getUser(userId):
  user = db.session.get(User, userId)
  if not user: return jsonify({"error": "User not found"}), 404

  return jsonify(user.to_dict())


@usersBp.route("/<userId>/streak")
def streak(userId):
  try:
    current_streak = getStreak(userId)
    return jsonify({"userId": userId, "streak": current_streak})
  except ValueError as e:
    return jsonify({"error": str(e)}), 404


@usersBp.route("/<userId>/notifications")
def notifications(userId):
  unreadOnly = request.args.get("unreadOnly", "false").lower() == "true"
  try:
    notifs = getNotifications(userId, unreadOnly=unreadOnly)
    return jsonify({"notifications": notifs, "count": len(notifs)})
  except ValueError as e:
    return jsonify({"error": str(e)}), 404


@usersBp.route("/notifications/<notificationId>/read", methods=["POST"])
def readNotification(notificationId):
  try:
    markAsRead(notificationId)
    return jsonify({"message": "Notification marked as read"})
  except ValueError as e:
    return jsonify({"error": str(e)}), 404