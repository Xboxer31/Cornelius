
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

import numpy as np

from identity_registry import VoiceIdentityRegistry


def embedding(seed):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=256).astype(np.float32)
    return v / np.linalg.norm(v)


class TransactionalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pid = str(uuid.uuid4())
        self.registry = VoiceIdentityRegistry(
            Path(self.tmp.name),
            lambda value: value == self.pid
        )

    def test_replace_preserves_previous_on_publish_failure(self):
        self.registry.enroll(self.pid, embedding(1))
        before = self.registry.get(self.pid)

        with patch.object(
            self.registry, "_publish",
            side_effect=OSError("simulated disk error")
        ):
            with self.assertRaises(OSError):
                self.registry.replace(
                    self.pid, [embedding(2)]
                )

        self.assertEqual(self.registry.get(self.pid), before)
        self.assertTrue(self.registry.validate())

    def test_reject_path_traversal(self):
        self.registry.enroll(self.pid, embedding(3))
        path = Path(self.tmp.name) / "registry.json"
        data = path.read_text().replace(
            ".npy", "/../../escape.npy"
        )
        path.write_text(data)

        with self.assertRaises(ValueError):
            self.registry.validate()

    def test_replace_success(self):
        self.registry.enroll(self.pid, embedding(4))
        self.registry.replace(
            self.pid, [embedding(5), embedding(6)]
        )
        self.assertEqual(
            len(self.registry.get(self.pid)["embeddingFiles"]), 2
        )
        self.assertTrue(self.registry.validate())


if __name__ == "__main__":
    unittest.main()
