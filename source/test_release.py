"""Offline tests for safe model downloads."""
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from release import fetch_model, MODEL_URL


class FetchTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.model = Path(tmp.name) / "Kai.glb"
        self.expected = hashlib.sha256(b"test-model").hexdigest()

    @patch("release.urllib.request.urlopen")
    def test_download_then_reuse(self, request):
        request.return_value = io.BytesIO(b"test-model")
        fetch_model(self.model, self.expected)
        fetch_model(self.model, self.expected)
        request.assert_called_once_with(MODEL_URL, timeout=120)
        self.assertEqual(self.model.read_bytes(), b"test-model")

    @patch("release.urllib.request.urlopen")
    def test_reject_an_incomplete_download(self, request):
        request.return_value = io.BytesIO(b"truncated")
        with self.assertRaises(ValueError):
            fetch_model(self.model, self.expected)
        self.assertEqual(list(self.model.parent.iterdir()), [])

    @patch("release.urllib.request.urlopen")
    def test_protect_a_modified_model(self, request):
        self.model.write_bytes(b"sculpt in progress")
        with self.assertRaises(ValueError):
            fetch_model(self.model, self.expected)
        request.assert_not_called()
        self.assertEqual(self.model.read_bytes(), b"sculpt in progress")
