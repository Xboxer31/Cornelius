
"""
RC1-D-60D | Multi-user Voice Shadow Comparator
Author: Gregory TETARD / Jarvis-Copilot
Version: 0.1.0

Read-only biometric comparison.
No profile selection or memory access.
"""

import numpy as np


class MultiUserShadow:
    def __init__(self, references, threshold=0.78, margin=0.05):
        self.references = references
        self.threshold = threshold
        self.margin = margin

    def compare(self, embedding):
        vector = np.asarray(embedding, dtype=np.float32)

        if vector.shape != (256,) or not np.isfinite(vector).all():
            raise ValueError("Invalid embedding")

        norm = float(np.linalg.norm(vector))

        if not 0.99 <= norm <= 1.01:
            raise ValueError("Embedding not normalized")

        scores = []

        for profile_id, embeddings in self.references.items():
            values = []

            for reference in embeddings:
                ref = np.asarray(reference, dtype=np.float32)

                if ref.shape != (256,) or not np.isfinite(ref).all():
                    continue

                ref_norm = float(np.linalg.norm(ref))

                if not 0.99 <= ref_norm <= 1.01:
                    continue

                values.append(float(np.dot(vector, ref)))

            if values:
                scores.append((profile_id, max(values)))

        scores.sort(key=lambda item: item[1], reverse=True)

        if not scores:
            return {
                "decision": "unknown",
                "best_profile_id": None,
                "best_score": None,
                "second_score": None,
                "margin": None,
            }

        best_profile, best_score = scores[0]
        second_score = scores[1][1] if len(scores) > 1 else None
        difference = (
            best_score - second_score
            if second_score is not None else None
        )

        if best_score < self.threshold:
            decision = "unknown"
        elif difference is not None and difference < self.margin:
            decision = "ambiguous"
        else:
            decision = "candidate"

        return {
            "decision": decision,
            "best_profile_id": best_profile if decision == "candidate" else None,
            "best_score": round(best_score, 6),
            "second_score": round(second_score, 6) if second_score is not None else None,
            "margin": round(difference, 6) if difference is not None else None,
        }
