"""
app.py — Mixtape

Flask application factory and database setup.
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

db = SQLAlchemy()


def createApp(config=None):
  app = Flask(__name__)

  # Default configuration
  app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///mixtape.db")
  app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
  app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")

  if config: app.config.update(config)

  db.init_app(app)

  # Register blueprints
  from routes.songs import songsBp
  from routes.playlists import playlistsBp
  from routes.users import usersBp
  from routes.feed import feedBp

  app.register_blueprint(songsBp, url_prefix="/songs")
  app.register_blueprint(playlistsBp, url_prefix="/playlists")
  app.register_blueprint(usersBp, url_prefix="/users")
  app.register_blueprint(feedBp, url_prefix="/feed")

  with app.app_context():
    db.create_all()

  return app


if __name__ == "__main__":
  app = createApp()
  app.run(debug=True)