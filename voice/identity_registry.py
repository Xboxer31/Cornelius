
"""
RC1-D-60B-05A | Transactional Voice Identity Registry
Author: Gregory TETARD / Jarvis-Copilot
Version: 0.2.0

Staging only. No production integration.
"""

from contextlib import contextmanager
from pathlib import Path
import fcntl
import json
import os
import re
import tempfile
import time
import uuid

import numpy as np


UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-"
    r"[0-9a-f]{4}-[0-9a-f]{12}$"
)

FILE_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-"
    r"[0-9a-f]{4}-[0-9a-f]{12}\.npy$"
)


class VoiceIdentityRegistry:
    def __init__(self, root, profile_exists):
        self.root = Path(root)
        self.profile_exists = profile_exists
        self.registry = self.root / "registry.json"
        self.embeddings = self.root / "embeddings"
        self.lockfile = self.root / ".registry.lock"

    def _valid_profile(self, profile_id):
        if not isinstance(profile_id, str) or not UUID_RE.fullmatch(profile_id):
            raise ValueError("Invalid profile UUID")
        if str(uuid.UUID(profile_id)) != profile_id:
            raise ValueError("Noncanonical UUID")
        if not self.profile_exists(profile_id):
            raise ValueError("Unknown profile")
        return profile_id

    def _valid_embedding(self, vector):
        arr = np.asarray(vector)
        if arr.shape != (256,) or arr.dtype != np.float32:
            raise ValueError("Expected float32[256]")
        if not np.isfinite(arr).all():
            raise ValueError("Invalid embedding values")
        norm = float(np.linalg.norm(arr))
        if not 0.99 <= norm <= 1.01:
            raise ValueError("Embedding not normalized")
        return arr

    def _check_storage_path(self, path):
        path = Path(path)
        if path.is_symlink():
            raise ValueError("Biometric symlink rejected")
        for parent in path.parents:
            if parent == self.root.parent:
                break
            if parent.is_symlink():
                raise ValueError("Biometric parent symlink rejected")

    def _safe_file(self, profile_id, name):
        if not isinstance(name, str) or not FILE_RE.fullmatch(name):
            raise ValueError("Invalid embedding filename")
        path = self.embeddings / profile_id / name
        self._check_storage_path(path)
        return path

    @contextmanager
    def _locked(self):
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(
            self.lockfile,
            os.O_CREAT | os.O_RDWR,
            0o600
        )
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def _read(self):
        if not self.registry.exists():
            return {"version": 1, "profiles": {}}
        data = json.loads(self.registry.read_text())
        if data.get("version") != 1 or not isinstance(data.get("profiles"), dict):
            raise ValueError("Invalid registry")
        for pid, record in data["profiles"].items():
            self._valid_profile(pid)
            if not isinstance(record, dict):
                raise ValueError("Invalid profile record")
            files = record.get("embeddingFiles")
            if not isinstance(files, list):
                raise ValueError("Invalid embedding list")
            for name in files:
                self._safe_file(pid, name)
        return data

    def _publish(self, data):
        fd, name = tempfile.mkstemp(
            prefix=".registry-",
            dir=self.root
        )
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(data, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(name, 0o600)
            os.replace(name, self.registry)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def _write_embedding(self, profile_id, vector):
        folder = self.embeddings / profile_id
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        destination = self._safe_file(
            profile_id, str(uuid.uuid4()) + ".npy"
        )
        fd, temporary = tempfile.mkstemp(
            prefix=".embedding-", dir=folder
        )
        try:
            with os.fdopen(fd, "wb") as f:
                np.save(f, vector, allow_pickle=False)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(temporary, 0o600)
            os.replace(temporary, destination)
            return destination
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def list(self):
        with self._locked():
            return self._read()["profiles"]

    def get(self, profile_id):
        self._valid_profile(profile_id)
        with self._locked():
            return self._read()["profiles"].get(profile_id)

    def enroll(self, profile_id, vector):
        self._valid_profile(profile_id)
        arr = self._valid_embedding(vector)
        with self._locked():
            data = self._read()
            record = data["profiles"].get(profile_id, {
                "enabled": True,
                "modelVersion": "resemblyzer-v2",
                "embeddingFiles": [],
                "enrolledAt": int(time.time() * 1000),
            })
            path = self._write_embedding(profile_id, arr)
            record["embeddingFiles"].append(path.name)
            record["updatedAt"] = int(time.time() * 1000)
            data["profiles"][profile_id] = record
            try:
                self._publish(data)
            except Exception:
                path.unlink(missing_ok=True)
                raise
            return record

    def replace(self, profile_id, vectors):
        self._valid_profile(profile_id)
        arrays = [self._valid_embedding(v) for v in vectors]
        if not arrays:
            raise ValueError("At least one embedding required")

        with self._locked():
            data = self._read()
            previous = data["profiles"].get(profile_id)
            new_paths = []
            try:
                for arr in arrays:
                    new_paths.append(self._write_embedding(profile_id, arr))
                now = int(time.time() * 1000)
                data["profiles"][profile_id] = {
                    "enabled": True,
                    "modelVersion": "resemblyzer-v2",
                    "embeddingFiles": [p.name for p in new_paths],
                    "enrolledAt": previous.get("enrolledAt", now) if previous else now,
                    "updatedAt": now,
                }
                self._publish(data)
            except Exception:
                for path in new_paths:
                    path.unlink(missing_ok=True)
                raise

            if previous:
                for name in previous["embeddingFiles"]:
                    self._safe_file(profile_id, name).unlink(missing_ok=True)

            return data["profiles"][profile_id]

    def disable(self, profile_id):
        self._valid_profile(profile_id)
        with self._locked():
            data = self._read()
            if profile_id not in data["profiles"]:
                raise ValueError("Voice identity not enrolled")
            data["profiles"][profile_id]["enabled"] = False
            data["profiles"][profile_id]["updatedAt"] = int(time.time() * 1000)
            self._publish(data)

    def remove(self, profile_id):
        self._valid_profile(profile_id)
        with self._locked():
            data = self._read()
            previous = data["profiles"].pop(profile_id, None)
            if previous:
                self._publish(data)
                for name in previous["embeddingFiles"]:
                    self._safe_file(profile_id, name).unlink(missing_ok=True)

    def validate(self):
        with self._locked():
            data = self._read()
            for pid, record in data["profiles"].items():
                for name in record["embeddingFiles"]:
                    path = self._safe_file(pid, name)
                    self._valid_embedding(
                        np.load(path, allow_pickle=False)
                    )
            return True

    def recover(self):
        """
        Remove orphaned embedding files after interrupted writes.
        Never remove files referenced by registry.json.
        """
        with self._locked():
            data = self._read()
            referenced = set()

            for pid, record in data["profiles"].items():
                for name in record["embeddingFiles"]:
                    referenced.add((pid, name))

            removed = []

            if not self.embeddings.exists():
                return removed

            for folder in self.embeddings.iterdir():
                if not folder.is_dir() or folder.is_symlink():
                    continue

                pid = folder.name

                for path in folder.iterdir():
                    if not path.is_file() or path.is_symlink():
                        continue

                    if not FILE_RE.fullmatch(path.name):
                        continue

                    if (pid, path.name) in referenced:
                        continue

                    path.unlink()
                    removed.append(str(path))

            return removed
