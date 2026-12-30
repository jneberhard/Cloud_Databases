import os
import unittest
from unittest.mock import patch
from server import app

class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_unauthorized_writes_do_not_touch_db(self):
        with patch.dict(os.environ, {"CATALOG_EDITOR_TOKEN": "a"*32}), patch("server.get_db") as db:
            for method, path in [("POST", "/api/artists"), ("PUT", "/api/artists/record"), ("DELETE", "/api/artists/record")]:
                self.assertEqual(self.client.open(path, method=method).status_code, 403)
                self.assertEqual(self.client.open(path, method=method, headers={"Authorization": "Bearer wrong"}).status_code, 403)
            db.assert_not_called()

    def test_missing_or_short_token_fails_closed(self):
        with patch.dict(os.environ, {"CATALOG_EDITOR_TOKEN": ""}):
            self.assertEqual(self.client.post("/api/songs").status_code, 403)
        with patch.dict(os.environ, {"CATALOG_EDITOR_TOKEN": "short"}):
            self.assertFalse(self.client.get("/api/editor", headers={"Authorization": "Bearer short"}).json["authorized"])

    def test_owner_status_no_cache(self):
        with patch.dict(os.environ, {"CATALOG_EDITOR_TOKEN": "a"*32}):
            result = self.client.get("/api/editor", headers={"Authorization": "Bearer " + "a"*32})
            self.assertTrue(result.json["authorized"])
            self.assertEqual(result.headers["Cache-Control"], "no-store")

    def test_public_catalog_read_with_mock_db(self):
        with patch("server.serialize_docs", return_value=[]):
            self.assertEqual(self.client.get("/api/catalog").status_code, 200)

    def test_owner_can_create_with_mock_database(self):
        with patch.dict(os.environ, {"CATALOG_EDITOR_TOKEN": "a"*32}), patch("server.get_db") as db:
            ref = db.return_value.collection.return_value.document.return_value
            ref.id = "fixture-artist"
            response = self.client.post("/api/artists", json={"name":"Example Artist"}, headers={"Authorization": "Bearer " + "a"*32})
            self.assertEqual(response.status_code, 201)
            ref.set.assert_called_once_with({"name": "Example Artist", "country": "", "year": None})

    def test_headers(self):
        result = self.client.get("/")
        self.assertEqual(result.status_code, 200)
        result.close()
        self.assertEqual(result.headers["X-Frame-Options"], "DENY")
        self.assertIn("frame-ancestors 'none'", result.headers["Content-Security-Policy"])
