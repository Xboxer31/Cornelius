
import tempfile
import unittest
import uuid
from pathlib import Path

import numpy as np

from identity_registry import VoiceIdentityRegistry


def embedding(seed):
    rng = np.random.default_rng(seed)
    vector = rng.normal(size=256).astype(np.float32)
    return vector / np.linalg.norm(vector)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.alice = str(uuid.uuid4())
        self.bob = str(uuid.uuid4())

        self.profiles = {self.alice, self.bob}

        self.registry = VoiceIdentityRegistry(
            Path(self.tmp.name),
            lambda profile_id: profile_id in self.profiles
        )

    def test_multiple_users(self):
        self.registry.enroll(self.alice, embedding(1))
        self.registry.enroll(self.bob, embedding(2))

        self.assertEqual(len(self.registry.list()), 2)
        self.assertTrue(self.registry.validate())

    def test_unknown_profile(self):
        with self.assertRaises(ValueError):
            self.registry.enroll(str(uuid.uuid4()), embedding(3))

    def test_invalid_embedding(self):
        with self.assertRaises(ValueError):
            self.registry.enroll(
                self.alice,
                np.zeros(256, dtype=np.float32)
            )

    def test_disable(self):
        self.registry.enroll(self.alice, embedding(4))
        self.registry.disable(self.alice)

        self.assertFalse(
            self.registry.get(self.alice)["enabled"]
        )

    def test_remove(self):
        self.registry.enroll(self.alice, embedding(5))
        self.registry.remove(self.alice)

        self.assertIsNone(self.registry.get(self.alice))

    def test_replace(self):
        self.registry.enroll(self.alice, embedding(6))
        self.registry.replace(
            self.alice,
            [embedding(7), embedding(8)]
        )

        self.assertEqual(
            len(self.registry.get(self.alice)["embeddingFiles"]),
            2
        )

    def test_invalid_replace_preserves_previous(self):
        self.registry.enroll(self.alice, embedding(9))

        before = self.registry.get(self.alice)

        with self.assertRaises(ValueError):
            self.registry.replace(
                self.alice,
                [np.zeros(256, dtype=np.float32)]
            )

        self.assertEqual(
            self.registry.get(self.alice),
            before
        )


if __name__ == "__main__":
    unittest.main()
