import base64
import json
import os
import sys
from pathlib import Path

from enrollment import generate_embedding
from identity_registry import VoiceIdentityRegistry


def main():
    request = json.loads(sys.stdin.read())
    profile_id = request["profileId"]
    root = Path(request["registryRoot"])

    # Profile existence is checked by the authenticated Node backend.
    registry = VoiceIdentityRegistry(
        root,
        lambda value: value == profile_id
    )

    operation = request["operation"]

    if operation == "status":
        record = registry.get(profile_id)
        print(json.dumps({
            "enabled": bool(record and record["enabled"]),
            "samples": len(record["embeddingFiles"]) if record else 0
        }))
        return

    if operation == "remove":
        registry.remove(profile_id)
        print(json.dumps({"enabled": False, "samples": 0}))
        return

    if operation == "identify-shadow":
        import time
        from multi_user_shadow import MultiUserShadow
        from registry_loader import load_references

        pcm = base64.b64decode(request["pcm"], validate=True)

        if not 160000 <= len(pcm) <= 320000:
            raise ValueError("Invalid PCM size")

        from resemblyzer import VoiceEncoder
        import torch

        original_load = torch.load

        def trusted_load(*args, **kwargs):
            kwargs["weights_only"] = False
            return original_load(*args, **kwargs)

        torch.load = trusted_load
        try:
            encoder = VoiceEncoder(device="cpu")
        finally:
            torch.load = original_load

        embedding = generate_embedding(pcm, encoder)

        references = load_references(root)

        started = time.perf_counter()
        result = MultiUserShadow(references).compare(embedding)
        comparison_ms = round(
            (time.perf_counter() - started) * 1000, 4
        )

        print(json.dumps({
            "expectedProfileId": profile_id,
            "bestProfileId": result["best_profile_id"],
            "bestScore": result["best_score"],
            "secondScore": result["second_score"],
            "margin": result["margin"],
            "decision": result["decision"],
            "comparisonMs": comparison_ms,
        }))
        return

    if operation not in ("enroll", "replace"):
        raise ValueError("Unsupported operation")

    pcm = base64.b64decode(request["pcm"], validate=True)

    if not 160000 <= len(pcm) <= 320000:
        raise ValueError("Invalid PCM size")

    from resemblyzer import VoiceEncoder

    # Trusted local legacy Resemblyzer checkpoint only.
    import torch
    original_load = torch.load

    def trusted_load(*args, **kwargs):
        kwargs["weights_only"] = False
        return original_load(*args, **kwargs)

    torch.load = trusted_load
    try:
        encoder = VoiceEncoder(device="cpu")
    finally:
        torch.load = original_load
    embedding = generate_embedding(pcm, encoder)

    if operation == "replace":
        record = registry.replace(profile_id, [embedding])
    else:
        record = registry.enroll(profile_id, embedding)

    print(json.dumps({
        "enabled": record["enabled"],
        "samples": len(record["embeddingFiles"])
    }))


if __name__ == "__main__":
    main()
