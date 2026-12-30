"""Vercel-ready Flask application for the Music Lovers catalog."""

from __future__ import annotations

import json
import hmac
import os
from pathlib import Path
from typing import Any

import firebase_admin
from firebase_admin import credentials, firestore
from flask import Flask, jsonify, request, send_from_directory


ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder="public", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024


def editor_authorized():
    configured = os.getenv("CATALOG_EDITOR_TOKEN", "")
    supplied = request.headers.get("Authorization", "")
    return len(configured) >= 32 and hmac.compare_digest(
        supplied.encode("utf-8"), ("Bearer " + configured).encode("utf-8")
    )


@app.before_request
def authorize_catalog_writes():
    if request.path.startswith("/api/") and request.method not in {"GET", "HEAD", "OPTIONS"}:
        if not editor_authorized():
            return jsonify(error="Owner authorization is required to edit the catalog."), 403


@app.get("/api/editor")
def editor_status():
    return jsonify(authorized=editor_authorized()), 200


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response



def get_db():
    """Create one Firestore client per warm serverless function instance."""
    if not firebase_admin._apps:
        service_account = os.getenv("FIREBASE_SERVICE_ACCOUNT")
        local_key = ROOT / "credentials" / "serviceAccountKey.json"

        if service_account:
            try:
                credential = credentials.Certificate(json.loads(service_account))
            except json.JSONDecodeError as exc:
                raise RuntimeError("FIREBASE_SERVICE_ACCOUNT is not valid JSON") from exc
        elif local_key.exists():
            credential = credentials.Certificate(str(local_key))
        else:
            raise RuntimeError(
                "Set FIREBASE_SERVICE_ACCOUNT to the Firebase service-account JSON."
            )

        firebase_admin.initialize_app(credential)

    return firestore.client(database_id=os.getenv("FIRESTORE_DATABASE", "default"))


def serialize_docs(collection: str) -> list[dict[str, Any]]:
    records = []
    for document in get_db().collection(collection).stream():
        fields = {"albums": ("title", "genre", "year", "tracklist"), "artists": ("name", "country", "year"), "songs": ("title", "artist_id", "duration", "album_ids")}
        raw = document.to_dict() or {}
        record = {key: raw[key] for key in fields[collection] if key in raw}
        record["id"] = document.id
        records.append(record)
    return records


def clean_text(value: Any, field: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError(f"{field} is required")
    return text


def clean_int(value: Any, field: str, minimum: int = 0) -> int:
    try:
        result = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a number") from exc
    if result < minimum:
        raise ValueError(f"{field} must be at least {minimum}")
    return result


def normalize_payload(collection: str, payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    if collection == "artists":
        return {
            "name": clean_text(payload.get("name"), "Artist name"),
            "country": str(payload.get("country") or "").strip(),
            "year": clean_int(payload.get("year"), "Year", 0)
            if payload.get("year") not in (None, "")
            else None,
        }
    if collection == "songs":
        return {
            "title": clean_text(payload.get("title"), "Song title"),
            "artist_id": payload.get("artist_id") or None,
            "duration": clean_int(payload.get("duration", 0), "Duration", 0),
            "album_ids": list(dict.fromkeys(payload.get("album_ids") or [])),
        }
    if collection == "albums":
        tracklist = payload.get("tracklist") or []
        normalized_tracks = [
            {"song_id": item["song_id"], "order": index}
            for index, item in enumerate(tracklist, start=1)
            if isinstance(item, dict) and item.get("song_id")
        ]
        return {
            "title": clean_text(payload.get("title"), "Album title"),
            "genre": str(payload.get("genre") or "").strip(),
            "year": clean_int(payload.get("year"), "Year", 0)
            if payload.get("year") not in (None, "")
            else None,
            "tracklist": normalized_tracks,
        }
    raise ValueError("Unknown collection")


def sync_album_links(album_id: str, old_tracks: list, new_tracks: list) -> None:
    db = get_db()
    old_ids = {track.get("song_id") for track in old_tracks if track.get("song_id")}
    new_ids = {track.get("song_id") for track in new_tracks if track.get("song_id")}
    batch = db.batch()

    for song_id in new_ids - old_ids:
        batch.update(
            db.collection("songs").document(song_id),
            {"album_ids": firestore.ArrayUnion([album_id])},
        )
    for song_id in old_ids - new_ids:
        batch.update(
            db.collection("songs").document(song_id),
            {"album_ids": firestore.ArrayRemove([album_id])},
        )
    if old_ids != new_ids:
        batch.commit()


def sync_song_links(song_id: str, old_album_ids: list, new_album_ids: list) -> None:
    """Keep each album tracklist consistent when a song is edited."""
    db = get_db()
    old_ids = set(old_album_ids)
    new_ids = set(new_album_ids)
    batch = db.batch()

    for album_id in new_ids - old_ids:
        reference = db.collection("albums").document(album_id)
        snapshot = reference.get()
        if snapshot.exists:
            tracks = (snapshot.to_dict() or {}).get("tracklist", [])
            if not any(track.get("song_id") == song_id for track in tracks):
                tracks.append({"song_id": song_id, "order": len(tracks) + 1})
                batch.update(reference, {"tracklist": tracks})

    for album_id in old_ids - new_ids:
        reference = db.collection("albums").document(album_id)
        snapshot = reference.get()
        if snapshot.exists:
            tracks = (snapshot.to_dict() or {}).get("tracklist", [])
            tracks = [track for track in tracks if track.get("song_id") != song_id]
            tracks = [dict(track, order=index) for index, track in enumerate(tracks, 1)]
            batch.update(reference, {"tracklist": tracks})

    if old_ids != new_ids:
        batch.commit()


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/catalog")
def get_catalog():
    return jsonify(
        albums=serialize_docs("albums"),
        artists=serialize_docs("artists"),
        songs=serialize_docs("songs"),
    )


@app.post("/api/<collection>")
def create_record(collection: str):
    if collection not in {"albums", "artists", "songs"}:
        return jsonify(error="Unknown collection"), 404
    data = normalize_payload(collection, request.get_json(silent=True))
    reference = get_db().collection(collection).document()
    reference.set(data)
    if collection == "albums":
        sync_album_links(reference.id, [], data["tracklist"])
    elif collection == "songs":
        sync_song_links(reference.id, [], data["album_ids"])
    return jsonify(id=reference.id, **data), 201


@app.put("/api/<collection>/<record_id>")
def update_record(collection: str, record_id: str):
    if collection not in {"albums", "artists", "songs"}:
        return jsonify(error="Unknown collection"), 404
    reference = get_db().collection(collection).document(record_id)
    snapshot = reference.get()
    if not snapshot.exists:
        return jsonify(error="Record not found"), 404
    old_data = snapshot.to_dict() or {}
    data = normalize_payload(collection, request.get_json(silent=True))
    reference.set(data)
    if collection == "albums":
        sync_album_links(record_id, old_data.get("tracklist", []), data["tracklist"])
    elif collection == "songs":
        sync_song_links(record_id, old_data.get("album_ids", []), data["album_ids"])
    return jsonify(id=record_id, **data)


@app.delete("/api/<collection>/<record_id>")
def delete_record(collection: str, record_id: str):
    if collection not in {"albums", "artists", "songs"}:
        return jsonify(error="Unknown collection"), 404
    db = get_db()
    reference = db.collection(collection).document(record_id)
    snapshot = reference.get()
    if not snapshot.exists:
        return jsonify(error="Record not found"), 404

    batch = db.batch()
    if collection == "albums":
        for song in db.collection("songs").stream():
            if record_id in (song.to_dict() or {}).get("album_ids", []):
                batch.update(song.reference, {"album_ids": firestore.ArrayRemove([record_id])})
    elif collection == "songs":
        for album in db.collection("albums").stream():
            data = album.to_dict() or {}
            tracks = data.get("tracklist", [])
            updated = [track for track in tracks if track.get("song_id") != record_id]
            if len(updated) != len(tracks):
                updated = [dict(track, order=index) for index, track in enumerate(updated, 1)]
                batch.update(album.reference, {"tracklist": updated})
    elif collection == "artists":
        for song in db.collection("songs").stream():
            if (song.to_dict() or {}).get("artist_id") == record_id:
                batch.update(song.reference, {"artist_id": None})

    batch.delete(reference)
    batch.commit()
    return "", 204


@app.errorhandler(ValueError)
def invalid_input(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(RuntimeError)
def configuration_error(error):
    return jsonify(error="Catalog temporarily unavailable."), 503


if __name__ == "__main__":
    app.run()
