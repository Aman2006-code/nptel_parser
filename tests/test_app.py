import io
import os
import unittest
from unittest.mock import patch

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

with patch(
    "services.utils.get_courses",
    return_value={"Bootstrap test": [{"id": 98760, "institute": "Test Institute"}]},
) as _catalog_bootstrap_fetch:
    import app as app_module

from models import Course, db
from services.upload_parser import MAX_UPLOAD_BYTES


class ApplicationApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_module.app.config.update(
            TESTING=True,
        )
        with app_module.app.app_context():
            db.create_all()

    @classmethod
    def tearDownClass(cls):
        with app_module.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    def setUp(self):
        with app_module.app.app_context():
            db.drop_all()
            db.create_all()
            db.session.add(
                Course(
                    course_id="12345",
                    title="Algorithms",
                    institute="IIT Madras",
                )
            )
            db.session.commit()
        self.client = app_module.app.test_client()

    def test_homepage_renders_comparison_controls(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Course comparison", response.data)
        self.assertIn(b"Course Fit Index", response.data)

    def test_application_import_bootstraps_empty_catalog(self):
        _catalog_bootstrap_fetch.assert_called_once()

    def test_suggestions_require_two_characters_and_match_course(self):
        self.assertEqual(self.client.get("/suggest?q=a").json, [])

        response = self.client.get("/suggest?q=algo")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json[0]["course_id"], "12345")

    def test_match_course_is_case_insensitive_but_exact(self):
        response = self.client.get(
            "/match_course?title=algorithms&institute=iit%20madras"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["course_id"], "12345")
        self.assertEqual(
            self.client.get(
                "/match_course?title=algo&institute=iit%20madras"
            ).status_code,
            404,
        )

    def test_match_course_rejects_missing_fields(self):
        response = self.client.get("/match_course?title=Algorithms")

        self.assertEqual(response.status_code, 400)
        self.assertIn("required", response.json["error"])

    def test_match_course_reports_uninitialized_catalog(self):
        with app_module.app.app_context():
            db.session.query(Course).delete()
            db.session.commit()

        response = self.client.get(
            "/match_course?title=Algorithms&institute=IIT%20Madras"
        )

        self.assertEqual(response.status_code, 503)
        self.assertIn("init-catalog", response.json["error"])

    def test_upload_api_parses_valid_csv(self):
        response = self.client.post(
            "/parse_upload",
            data={
                "file": (
                    io.BytesIO(b"Course name,Institute offering\nAlgorithms,IIT Madras\n"),
                    "courses.csv",
                )
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json["courses"],
            [{"name": "Algorithms", "institute": "IIT Madras"}],
        )

    def test_upload_api_returns_validation_errors_as_json(self):
        response = self.client.post(
            "/parse_upload",
            data={
                "file": (io.BytesIO(b"name,school\nAlgo,IIT\n"), "courses.csv")
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Course name", response.json["error"])

    def test_upload_api_returns_413_for_oversized_request(self):
        content = b"x" * (MAX_UPLOAD_BYTES + 64 * 1024 + 1024)
        response = self.client.post(
            "/parse_upload",
            data={"file": (io.BytesIO(content), "courses.csv")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 413)
        self.assertIn("5 MB", response.json["error"])

    def test_lookup_returns_course_statistics(self):
        with (
            patch.object(app_module, "get_course_stats", return_value={"data": []}),
            patch.object(app_module, "average_stat", return_value={"score": 81.5}),
            patch.object(
                app_module,
                "add_parameters",
                return_value={"score": 81.5, "Subject": "Algorithms"},
            ),
        ):
            response = self.client.get("/look_up/12345")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["score"], 81.5)

    def test_lookup_reports_missing_course_and_unavailable_statistics(self):
        self.assertEqual(self.client.get("/look_up/99999").status_code, 404)

        with patch.object(app_module, "get_course_stats", return_value=None):
            response = self.client.get("/look_up/12345")

        self.assertEqual(response.status_code, 502)
        self.assertIn("unavailable", response.json["error"])

    def test_lookup_rejects_zero_registered_learner_statistics(self):
        with (
            patch.object(app_module, "get_course_stats", return_value={"data": [{}]}),
            patch.object(
                app_module, "average_stat", return_value={"Registered": 0}
            ),
        ):
            response = self.client.get("/look_up/12345")

        self.assertEqual(response.status_code, 502)
        self.assertIn("unavailable", response.json["error"])

    def test_catalog_command_initializes_only_when_empty(self):
        with app_module.app.app_context():
            db.session.query(Course).delete()
            db.session.commit()

        with patch.object(
            app_module,
            "get_courses",
            return_value={
                "Networks": [{"id": 98765, "institute": "IIT Bombay"}]
            },
        ) as get_courses:
            first = app_module.app.test_cli_runner().invoke(
                args=["init-catalog"]
            )
            second = app_module.app.test_cli_runner().invoke(
                args=["init-catalog"]
            )

        self.assertEqual(first.exit_code, 0, first.output)
        self.assertIn("Loaded 1 courses", first.output)
        self.assertEqual(second.exit_code, 0, second.output)
        self.assertIn("already initialized", second.output)
        get_courses.assert_called_once()


if __name__ == "__main__":
    unittest.main()
