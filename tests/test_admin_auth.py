import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.routing import APIRoute
from fastapi.security import HTTPBasicCredentials

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import app as activities_api


class TeacherAuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.teachers_file = Path(self.temp_dir.name) / "teachers.json"
        self.salt = b"0123456789abcdef"
        self.teachers_file.write_text(
            json.dumps(
                {
                    "teachers": [
                        {
                            "username": "teacher",
                            "salt": self.salt.hex(),
                            "password_hash": activities_api.hash_password("correct horse", self.salt, 100_000),
                            "iterations": 100_000,
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        self.file_patch = patch.object(activities_api, "TEACHERS_FILE", self.teachers_file)
        self.file_patch.start()

    def tearDown(self):
        self.file_patch.stop()
        self.temp_dir.cleanup()

    def test_accepts_configured_teacher_credentials(self):
        credentials = HTTPBasicCredentials(username="teacher", password="correct horse")
        self.assertEqual(activities_api.authenticate_teacher(credentials), "teacher")

    def test_rejects_incorrect_password(self):
        credentials = HTTPBasicCredentials(username="teacher", password="incorrect")
        with self.assertRaises(HTTPException) as error:
            activities_api.authenticate_teacher(credentials)
        self.assertEqual(error.exception.status_code, 401)

    def test_reports_missing_teacher_configuration(self):
        self.teachers_file.unlink()
        with self.assertRaises(HTTPException) as error:
            activities_api.load_teachers()
        self.assertEqual(error.exception.status_code, 503)

    def test_signup_and_unregister_routes_require_teacher_authentication(self):
        protected_paths = {
            "/activities/{activity_name}/signup",
            "/activities/{activity_name}/unregister",
        }
        routes = {
            route.path: route
            for route in activities_api.app.routes
            if isinstance(route, APIRoute)
        }
        for path in protected_paths:
            with self.subTest(path=path):
                dependencies = routes[path].dependant.dependencies
                self.assertIn(activities_api.authenticate_teacher, [dependency.call for dependency in dependencies])

    def test_activity_listing_remains_public(self):
        routes = {
            route.path: route
            for route in activities_api.app.routes
            if isinstance(route, APIRoute)
        }
        dependencies = routes["/activities"].dependant.dependencies
        self.assertNotIn(activities_api.authenticate_teacher, [dependency.call for dependency in dependencies])


if __name__ == "__main__":
    unittest.main()
