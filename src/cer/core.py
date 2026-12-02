"""Package-relative access and validation of CER's small JSON Schema subset."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
IDENTITY = "codex-engineering-research"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
DIGEST = re.compile(r"[a-f0-9]{64}")
SCHEMA_URL = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"


class CerError(ValueError):
    pass


def fail_if(condition, message):
    if condition:
        raise CerError(message)


def parse_json(content):
    def pairs(values):
        result = {}
        for key, value in values:
            fail_if(key in result, f"duplicate JSON key {key}")
            result[key] = value
        return result

    return json.loads(content, object_pairs_hook=pairs)

def load(path):
    return parse_json(path.read_text(encoding="utf-8"))


def dump(value):
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def is_link(path):
    if path.is_symlink():
        return True
    try:
        attrs = getattr(path.lstat(), "st_file_attributes", 0)
        return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
    except FileNotFoundError:
        return False


def contained(root, name):
    """Require a portable literal relative path with no links in any component."""
    fail_if(not isinstance(name, str) or not name or "\\" in name or ":" in name,
            f"invalid relative path: {name!r}")
    rel = PurePosixPath(name)
    fail_if(rel.is_absolute() or any(part in ("", ".", "..") for part in name.split("/")),
            f"invalid relative path: {name!r}")
    path = root
    for part in rel.parts:
        fail_if(part.rstrip(". ") != part or any(ord(c) < 32 for c in part),
                f"invalid path component: {part!r}")
        path = path / part
        fail_if(is_link(path), f"links are not permitted: {name}")
    fail_if(not path.resolve().is_relative_to(root.resolve()), f"path escapes root: {name}")
    return path


def write_atomic(path, content):
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def validate(data, schema, where="$"):
    """Validate the supported keywords used in the shipped contracts."""
    known = {"$schema", "$id", "title", "description", "const", "enum", "type", "properties",
             "required", "additionalProperties", "items", "minItems", "minLength",
             "maxLength", "minimum", "pattern", "anyOf"}
    fail_if(set(schema) - known, f"{where}: unsupported schema keywords {set(schema) - known}")
    if "anyOf" in schema:
        for option in schema["anyOf"]:
            try:
                validate(data, option, where)
                break
            except CerError:
                continue
        else:
            raise CerError(f"{where}: no allowed alternative")
    if "const" in schema:
        fail_if(type(data) is not type(schema["const"]) or data != schema["const"],
                f"{where}: expected {schema['const']!r}")
    if "enum" in schema:
        fail_if(data not in schema["enum"], f"{where}: unsupported value {data!r}")
    if "type" in schema:
        types = {"object": dict, "array": list, "string": str, "integer": int,
                 "boolean": bool, "null": type(None)}
        choices = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        fail_if(type(data) not in [types[choice] for choice in choices], f"{where}: expected {choices}")
    if isinstance(data, dict):
        fields = schema.get("properties", {})
        missing = set(schema.get("required", [])) - data.keys()
        fail_if(missing, f"{where}: missing {sorted(missing)}")
        extra = data.keys() - fields.keys()
        additional = schema.get("additionalProperties")
        fail_if(additional is False and extra, f"{where}: unexpected {sorted(extra)}")
        if isinstance(additional, dict):
            for key in extra:
                validate(data[key], additional, f"{where}.{key}")
        for key in data.keys() & fields.keys():
            validate(data[key], fields[key], f"{where}.{key}")
    if isinstance(data, list):
        fail_if(len(data) < schema.get("minItems", 0), f"{where}: too few items")
        for index, item in enumerate(data):
            if "items" in schema:
                validate(item, schema["items"], f"{where}[{index}]")
    if isinstance(data, str):
        fail_if(len(data) < schema.get("minLength", 0), f"{where}: too short")
        fail_if(len(data) > schema.get("maxLength", len(data)), f"{where}: too long")
        if "pattern" in schema:
            fail_if(re.search(schema["pattern"], data) is None, f"{where}: invalid pattern")
    if type(data) is int and "minimum" in schema:
        fail_if(data < schema["minimum"], f"{where}: below minimum")
    return data


def contract(name, value):
    path = contained(ROOT, f"contracts/{name}.schema.json")
    return validate(value, load(path))


def indexed(rows, key="id"):
    result = {}
    for row in rows:
        identity = row[key]
        fail_if(identity in result, f"duplicate {key}: {identity}")
        result[identity] = row
    return result
