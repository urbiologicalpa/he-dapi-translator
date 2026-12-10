"""Prepare deterministic synthetic-only R4 fixtures; no images are inferred."""
from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path

REVIEW_DIR = Path(__file__).resolve().parents[1]
FIXTURE_DIR = REVIEW_DIR / "fixtures"
REPO = REVIEW_DIR.parents[3]
SOURCE_PROTOCOL = REPO / "docs/review_protocol/protocol.json"
RULE_SHA = "41db7af8e5c41edcea62f9507f27095c647461592ae51b09a99993df92cf3c28"
DIRECTIONS = ("he2dapi", "dapi2he")
CONTROLS = (
    ("in_domain_low", "in_domain"),
    ("in_domain_high", "in_domain"),
    ("blank", "blank"),
    ("invalid", "invalid"),
    ("ood_schematic", "ood"),
    ("ood_low_signal", "ood"),
)


def png_bytes(seed: int, blank: bool = False) -> bytes:
    """Return a valid 16x16 RGB PNG made only from arithmetic patterns."""
    width = height = 16
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            value = 0 if blank else (seed * 29 + x * 11 + y * 7) % 256
            row.extend((value, (value + 37) % 256, (value + 83) % 256))
        rows.append(bytes(row))

    def chunk(kind: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b"")


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def main() -> None:
    protocol = json.loads(SOURCE_PROTOCOL.read_text())
    assert protocol["status"] == "DRAFT"
    assert not any(protocol["signoffs"][key] for key in ("protocol_owner", "human_pathologist_lead", "date_utc"))
    manifest_index = {"directions": {}}
    for direction_index, direction in enumerate(DIRECTIONS):
        source_dir = FIXTURE_DIR / "sources" / direction
        source_dir.mkdir(parents=True, exist_ok=True)
        cases = []
        for case_index, ((label, control_type),) in enumerate(zip(CONTROLS)):
            case_id = f"fixture_{label}"
            paths = []
            for side in ("a", "b"):
                path = source_dir / f"{side}{case_index}.png"
                if control_type == "invalid" and side == "b":
                    path.write_bytes(b"SYNTHETIC_INVALID_NOT_AN_IMAGE\n")
                else:
                    path.write_bytes(png_bytes(direction_index * 20 + case_index * 2 + (side == "b"), blank=control_type == "blank"))
                paths.append(str(path.relative_to(REPO)))
            cases.append({
                "case_id": case_id,
                "parent_id": f"parent_{case_index:02d}",
                "group_id": f"group_{case_index % 2}",
                "real": paths[0],
                "synth": paths[1],
                "stratum": "low" if case_index % 2 == 0 else "high",
                "direction": direction,
                "control_type": control_type,
                "expected_agent_action": "ABSTAIN",
                "synthetic_fixture": True,
            })
        manifest_path = FIXTURE_DIR / f"manifest_{direction}.json"
        write_json(manifest_path, {"cases": cases})
        lane_protocol = dict(protocol)
        lane_protocol["direction"] = direction
        lane_protocol["protocol_id"] = f"{protocol['protocol_id']}-synthetic-{direction}"
        write_json(FIXTURE_DIR / f"protocol_{direction}.json", lane_protocol)
        manifest_index["directions"][direction] = {
            "manifest": str(manifest_path.relative_to(REPO)),
            "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "case_count": len(cases),
            "control_types": sorted({case["control_type"] for case in cases}),
        }

    (FIXTURE_DIR / "instructions_he2dapi.txt").write_text(
        "R4 logistics fixture — forward lane\n"
        "Score each displayed image independently using only the supplied row.\n"
        "Do not seek source, model, paired-image, or other-reader information.\n"
        "Use ABSTAIN for blank, invalid, out-of-domain, or insufficient-evidence images.\n"
        "This fixture is not human validation or release evidence.\n"
    )
    (FIXTURE_DIR / "instructions_dapi2he.txt").write_text(
        "R4 logistics fixture — reverse lane\n"
        "Score each displayed image only as an H&E-like visualization.\n"
        "Do not call it recovered H&E and do not infer diagnostic equivalence.\n"
        "Score nuclear preservation, morphology plausibility, hallucination, artifacts, and saturation/blank appearance.\n"
        "Do not seek source, model, paired-image, or other-reader information.\n"
        "Use ABSTAIN for blank, invalid, out-of-domain, or insufficient-evidence images.\n"
        "This fixture is not human validation or release evidence.\n"
    )
    write_json(FIXTURE_DIR / "fixture_manifest.json", {
        "fixture_type": "synthetic_public_logistics_only",
        "patient_cases": False,
        "reader_contact_or_enrollment": False,
        "model_or_checkpoint_load": False,
        "test945_access": False,
        "rule_sha256": RULE_SHA,
        "source_protocol": str(SOURCE_PROTOCOL.relative_to(REPO)),
        "source_protocol_sha256": hashlib.sha256(SOURCE_PROTOCOL.read_bytes()).hexdigest(),
        "source_protocol_status": protocol["status"],
        "source_protocol_signoffs_empty": True,
        **manifest_index,
    })
    print(json.dumps({"status": "SYNTHETIC_FIXTURES_PREPARED", "directions": list(DIRECTIONS), "cases_per_direction": len(CONTROLS)}))


if __name__ == "__main__":
    main()
