
"""
PACKAGE-03B | Portable VoiceTag reference registry.

No personal embedding required at startup.
Read-only registry access.
"""

from pathlib import Path
import json
import re
import uuid

import numpy as np


FILE_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-"
    r"[0-9a-f]{4}-[0-9a-f]{12}\.npy$"
)


def load_references(root):
    root = Path(root)

    if root.is_symlink():
        raise ValueError("Registry symlink rejected")

    registry = root / "registry.json"

    if not registry.is_file():
        return {}

    if registry.is_symlink():
        raise ValueError("Registry file symlink rejected")

    data = json.loads(registry.read_text())

    if data.get("version") != 1:
        raise ValueError("Unsupported registry")

    references = {}

    for profile_id, record in data["profiles"].items():
        if str(uuid.UUID(profile_id)) != profile_id:
            raise ValueError("Invalid profile UUID")

        if not record.get("enabled", False):
            continue

        folder = root / "embeddings" / profile_id

        if folder.is_symlink():
            raise ValueError("Embedding directory symlink rejected")

        vectors = []

        for name in record.get("embeddingFiles", []):
            if not FILE_RE.fullmatch(name):
                raise ValueError("Invalid embedding filename")

            path = folder / name

            if path.is_symlink():
                raise ValueError("Embedding symlink rejected")

            vector = np.load(path, allow_pickle=False)

            if vector.shape != (256,) or vector.dtype != np.float32:
                raise ValueError("Invalid embedding format")

            if not np.isfinite(vector).all():
                raise ValueError("Invalid embedding values")

            norm = float(np.linalg.norm(vector))

            if not 0.99 <= norm <= 1.01:
                raise ValueError("Embedding not normalized")

            vectors.append(vector)

        if vectors:
            references[profile_id] = vectors

    return references
