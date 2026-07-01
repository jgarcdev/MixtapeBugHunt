"""routes/playlists.py — Mixtape playlist routes"""

from flask import Blueprint, request, jsonify
from services.playlistService import createPlaylist, getPlaylistSongs, getPlaylist, getUserPlaylists
from services.notificationService import addToPlaylist

playlistsBp = Blueprint("playlists", __name__)


@playlistsBp.route("/", methods=["POST"])
def create():
  data = request.get_json()
  name = data.get("name")
  createdBy = data.get("createdBy")
  isCollaborative = data.get("isCollaborative", True)
  if not name or not createdBy: return jsonify({"error": "name and createdBy are required"}), 400
  try:
    playlist = createPlaylist(name, createdBy, isCollaborative)
    return jsonify(playlist.to_dict()), 201
  except ValueError as e:
    return jsonify({"error": str(e)}), 400


@playlistsBp.route("/<playlistId>")
def getDetail(playlistId):
  try:
    playlist = getPlaylist(playlistId)
    return jsonify(playlist)
  except ValueError as e:
    return jsonify({"error": str(e)}), 404


@playlistsBp.route("/<playlistId>/songs")
def getSongs(playlistId):
  try:
    songs = getPlaylistSongs(playlistId)
    return jsonify({"songs": songs, "count": len(songs)})
  except ValueError as e:
    return jsonify({"error": str(e)}), 404


@playlistsBp.route("/<playlistId>/songs", methods=["POST"])
def addSong(playlistId):
  data = request.get_json()
  songId = data.get("songId")
  addedBy = data.get("addedBy")
  if not songId or not addedBy: return jsonify({"error": "songId and addedBy are required"}), 400
  try:
    addToPlaylist(playlistId, songId, addedBy)
    return jsonify({"message": "Song added to playlist"}), 201
  except ValueError as e:
    return jsonify({"error": str(e)}), 400