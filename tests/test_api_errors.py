import os
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy.exc import DataError

from jobserv.flask import create_app


class ApiErrorResponseTest(TestCase):
    def test_exception_details_require_flask_debug_one(self):
        app = create_app()
        client = app.test_client()
        errors = {
            "unexpected": (RuntimeError("internal detail"), 500),
            "database": (DataError("private SQL", {}, ValueError("bad value")), 400),
        }

        @app.get("/test-error/<kind>")
        def raise_error(kind):
            raise errors[kind][0]

        for debug in (None, "0", "true", "1"):
            with patch.dict(os.environ):
                if debug is None:
                    os.environ.pop("FLASK_DEBUG", None)
                else:
                    os.environ["FLASK_DEBUG"] = debug
                for kind, (error, status) in errors.items():
                    with self.subTest(debug=debug, kind=kind):
                        response = client.get(f"/test-error/{kind}")
                        self.assertEqual(status, response.status_code)
                        data = response.get_json()["data"]
                        self.assertIn("Correlation ID:", data["message"])
                        if debug == "1":
                            self.assertEqual(str(error), data["error_msg"])
                        else:
                            self.assertNotIn("error_msg", data)
                            self.assertNotIn(str(error), data["message"])
