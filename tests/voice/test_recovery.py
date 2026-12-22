
import multiprocessing
import os
import stat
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


def worker(root, profile_id, seed):
    registry = VoiceIdentityRegistry(
        root,
        lambda value: value == profile_id
    )
    registry.enroll(profile_id, embedding(seed))


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pid = str(uuid.uuid4())
        self.root = Path(self.tmp.name)
        self.registry = VoiceIdentityRegistry(
            self.root,
            lambda value: value == self.pid
        )

    def test_concurrent_enrollment(self):
        processes = [
            multiprocessing.Process(
                target=worker,
                args=(self.root, self.pid, seed)
            )
            for seed in (1, 2)
        ]

        for process in processes:
            process.start()

        for process in processes:
            process.join(timeout=15)
            self.assertEqual(process.exitcode, 0)

        record = self.registry.get(self.pid)
        self.assertEqual(len(record["embeddingFiles"]), 2)
        self.assertTrue(self.registry.validate())

    def test_recovery_preserves_referenced(self):
        record = self.registry.enroll(
            self.pid, embedding(3)
        )

        folder = self.root / "embeddings" / self.pid
        orphan = folder / (str(uuid.uuid4()) + ".npy")

        np.save(orphan, embedding(4))

        removed = self.registry.recover()

        self.assertIn(str(orphan), removed)
        self.assertFalse(orphan.exists())

        active = folder / record["embeddingFiles"][0]
        self.assertTrue(active.exists())
        self.assertTrue(self.registry.validate())

    def test_permissions(self):
        record = self.registry.enroll(
            self.pid, embedding(5)
        )

        folder = self.root / "embeddings" / self.pid
        file = folder / record["embeddingFiles"][0]

        self.assertEqual(
            stat.S_IMODE(file.stat().st_mode), 0o600
        )
        self.assertEqual(
            stat.S_IMODE(folder.stat().st_mode), 0o700
        )
        self.assertEqual(
            stat.S_IMODE(self.registry.registry.stat().st_mode),
            0o600
        )


if __name__ == "__main__":
    unittest.main()
