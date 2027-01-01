"""Read only an explicitly selected Onboarding 2.0 file. Never run its HTML."""
import base64
import hashlib
import json
import os
import re
from pathlib import Path

from .community_store import Blocked, distinct_keys, local, workspace


def suggest_source(downloads, appdata):
    """Suggest the newest standard export, then the installed original. Read no contents."""
    try:
        matches = [p for p in downloads.glob("Roz-encrypted-backup*.json")
                   if re.fullmatch(r"Roz-encrypted-backup(?: \(\d+\))?\.json", p.name, re.I)
                   and p.is_file() and not p.is_symlink()]
        if matches:
            return max(matches, key=lambda p: p.stat().st_mtime_ns)
        if appdata:
            original = appdata / "Roz Studio" / "Roz-Personal.html"
            if original.is_file() and not original.is_symlink():
                return original
    except OSError:
        pass
    return None


def read_envelope(path):
    path = workspace(Path(path))
    with local(path.parent, path.name).open("rb") as stream:
        raw = stream.read(6 * 1024 * 1024 + 1)
    if len(raw) > 6 * 1024 * 1024:
        raise Blocked("Select a backup under 6 MiB.")
    source = raw.decode("utf-8-sig")
    if path.suffix.lower() == ".html":
        # The original embedded draft cannot include later browser edits.
        match = re.search(r"\bseed\s*=\s*(?=\{)", source)
        if not match:
            raise ValueError("Unknown source")
        obj, _ = json.JSONDecoder(object_pairs_hook=distinct_keys).raw_decode(source, match.end())
    else:
        obj = json.loads(source, object_pairs_hook=distinct_keys)
    if not isinstance(obj, dict) or set(obj) != {"s", "i", "d"}:
        raise ValueError("Unknown format")
    salt, iv, data = (base64.b64decode(obj[k], validate=True) for k in ("s", "i", "d"))
    if len(salt) != 16 or len(iv) != 12 or not 16 < len(data) <= 4194304:
        raise ValueError("Invalid fields")
    return salt, iv, data


def unlock(path, code):
    if os.name != "nt":
        raise Blocked("Encrypted Onboarding import requires Windows.")
    from .windows_gcm import open_sealed
    try:
        salt, iv, data = read_envelope(path)
        key = hashlib.pbkdf2_hmac("sha256", code.strip().encode(), salt, 600000, 32)
        draft = json.loads(open_sealed(key, iv, data).decode(), object_pairs_hook=distinct_keys)
        return map_answers(draft)
    except (ValueError, TypeError, KeyError, OSError, RecursionError):
        raise Blocked("Could not unlock this file. Check your original code and backup. Nothing was saved.") from None


def map_answers(draft):
    p = draft["p"]
    if not isinstance(p, dict) or not any(k in p for k in ("roles", "skills", "experience")):
        raise ValueError("Missing profile")

    def field(name):
        value = p.get(name)
        if value is None:
            return ""
        if not isinstance(value, str) and not (name == "salary" and type(value) is int):
            raise ValueError("Unexpected profile field")
        return value.strip() if isinstance(value, str) else str(value)

    def entries(text, separator):
        result = {}
        for part in re.split(separator, text):
            item = " ".join(part.strip().lstrip("•- ").split())
            if item:
                result.setdefault(item.casefold(), item)
        return "\n".join(result.values())

    # A résumé city is not a work preference. Never infer a location from free text.
    evidence = "\n".join(field(k) for k in ("experience", "leadership", "history"))
    answers = {
        "roles": entries(field("roles"), r"[,;|\n]"),
        "skills": entries(field("skills"), r"[,;|\n]"),
        "locations": "",
        "minimum_salary": field("salary"),
        "evidence": entries(evidence, r"[\n•]"),
    }
    return answers, field("rules")
