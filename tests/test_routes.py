import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import svg


class GraphicStudioRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        users_dir = Path(self.temp_dir.name) / "users"
        users_dir.mkdir(parents=True, exist_ok=True)
        self.users_dir_patch = patch.object(svg, "USERS_DIR", users_dir)
        self.users_dir_patch.start()
        self.addCleanup(self.users_dir_patch.stop)

        self.user = {
            "id": "12345678-1234-1234-1234-123456789abc",
            "email": "test@example.com",
        }
        self.auth_patch = patch.object(svg, "current_user", return_value=self.user)
        self.auth_patch.start()
        self.addCleanup(self.auth_patch.stop)

        svg.app.config.update(TESTING=True)
        self.client = svg.app.test_client()

    def test_protected_history_requires_authentication(self):
        with patch.object(svg, "current_user", return_value=None):
            response = self.client.get("/history")
        self.assertEqual(response.status_code, 401)

    def test_convert_history_and_download(self):
        image_buffer = io.BytesIO()
        Image.new("RGB", (8, 8), (20, 80, 160)).save(image_buffer, format="PNG")
        image_buffer.seek(0)

        response = self.client.post(
            "/convert",
            data={
                "image": (image_buffer, "test.png"),
                "colors": "4",
                "width": "64",
                "background": "transparent",
                "mode": "color",
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))

        result = response.get_json()
        self.assertTrue(result["id"])
        self.assertIn("<svg", result["svg"])

        history_response = self.client.get("/history")
        self.assertEqual(history_response.status_code, 200)
        history = history_response.get_json()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["id"], result["id"])

        download_response = self.client.get("/download/" + result["id"])
        self.assertEqual(download_response.status_code, 200)
        self.assertIn("image/svg+xml", download_response.content_type)
        self.assertIn(b"<svg", download_response.data)


if __name__ == "__main__":
    unittest.main()
