"""Explicit local import of a licensed, unchanged Tanzil numbered UTF-8 file."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from islamic_knowledge.coverage_pro import verse_index
from islamic_knowledge.contracts import content_hash


def prepare_corpus(raw: bytes, expected_sha256: str):
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("File does not match independently recorded checksum")
    text = raw.decode("utf-8")
    rows, notices = {}, []
    for line in text.splitlines():
        if line.startswith("#"):
            notices.append(line)
            continue
        if not line.strip():
            continue
        parts = line.split("|", 2)
        if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
            raise ValueError("Expected numbered Tanzil text, no unrecognized lines")
        key = f"{parts[0]}:{parts[1]}"
        if key in rows or not parts[2].strip():
            raise ValueError("Duplicate or empty verse")
        rows[key] = {"text": parts[2], "sha256": content_hash(parts[2])}
    if set(rows) != verse_index():
        raise ValueError("Corpus must cover exactly all expected locators")
    notice = "\n".join(notices)
    if "Tanzil" not in notice or "Copyright" not in notice or "License" not in notice:
        raise ValueError("Original copyright/license notice required")
    return {"edition": "Tanzil Uthmani (operator-declared)",
            "version": "1.1 (operator-declared)", "source": "https://tanzil.net/",
            "file_sha256": expected_sha256, "original_notice": notice,
            "authentication": "unverified", "scholar_review": "pending",
            "verses": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    if args.source.stat().st_size > 20_000_000:
        raise ValueError("Source exceeds bounded corpus size")
    data = prepare_corpus(args.source.read_bytes(), args.sha256)
    # Atomic create-only: never overwrite an existing corpus.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.destination.parent,
                                     delete=False) as temp:
        name = temp.name
        try:
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.flush()
            os.fsync(temp.fileno())
            os.link(name, args.destination)
        finally:
            os.unlink(name)


if __name__ == "__main__":
    main()
