"""Bounded, Git-scoped Python structure and import graph."""
from __future__ import annotations

import ast
import io
import keyword
import shutil
import subprocess
import tokenize
from collections import deque
from pathlib import Path

from .core import CerError, contained, digest, dump, fail_if, load, write_atomic
from .state import relative_artifact, workspace_id, workspace_path

MAX_FILES = 5000
MAX_FILE_SIZE = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024


def snapshot(root):
    fail_if(not shutil.which("git"), "git is required for codebase indexing")
    git = ["git", "-C", str(root)]
    top = subprocess.run([*git, "rev-parse", "--show-toplevel"], capture_output=True, encoding="utf-8",
                         timeout=10, check=False)
    fail_if(top.returncode or Path(top.stdout.strip()).resolve() != root,
            "graph workspace must be the Git root")
    result = subprocess.check_output([*git, "ls-files", "-z", "--cached", "--others",
                                      "--exclude-standard"], timeout=20)
    paths = sorted({name for name in result.decode("utf-8").split("\0") if name.endswith(".py")
                    and not name.startswith(".cer/")})
    fail_if(len(paths) > MAX_FILES, f"index limit exceeded ({MAX_FILES} Python paths)")
    files = {}
    notes = []
    total = 0
    for name in paths:
        try:
            path = contained(root, name)
        except CerError:
            notes.append({"path": name, "reason": "unsafe path or link"})
            continue
        if not path.is_file():
            continue
        size = path.stat().st_size
        if size > MAX_FILE_SIZE:
            notes.append({"path": name, "reason": "file size limit"})
            continue
        total += size
        fail_if(total > MAX_TOTAL_BYTES, "index byte budget exceeded")
        files[name] = path.read_bytes()
    return files, notes


def fingerprint(files, notes):
    return digest(dump({"files": {key: digest(value) for key, value in files.items()},
                        "omitted": notes}).encode())


def module_name(path, source_roots):
    name = Path(path).with_suffix("").as_posix()
    for root in source_roots:
        if name.startswith(root + "/"):
            name = name.removeprefix(root + "/")
            break
    parts = name.split("/")
    if parts[-1] == "__init__":
        parts.pop()
    if not all(part.isidentifier() and not keyword.iskeyword(part) for part in parts):
        return ""
    return ".".join(parts)


def build(workspace, task_id, output, source_roots=("src",)):
    root = workspace_path(workspace)
    file = relative_artifact(root, task_id, output)
    fail_if(not file.is_relative_to(root / ".cer" / "tasks" / task_id),
            "graph output belongs inside the current task directory")
    fail_if(file.suffix != ".json", "use a .json file for the graph")
    for source_root in source_roots:
        contained(root, source_root)
    files, omitted = snapshot(root)
    modules = {}
    for path in files:
        name = module_name(path, source_roots)
        if name:
            modules.setdefault(name, []).append(path)
    diagnostics = list(omitted)
    for key, paths in modules.items():
        if len(paths) > 1:
            diagnostics.append({"path": key, "reason": "ambiguous module; local edges omitted"})
    names = {key: paths[0] for key, paths in modules.items() if len(paths) == 1}
    nodes = {}
    edges = set()
    for path, raw in files.items():
        try:
            encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
            tree = ast.parse(raw.decode(encoding), filename=path)
        except (SyntaxError, UnicodeError, LookupError) as exc:
            diagnostic = {"path": path, "reason": f"parse error: {type(exc).__name__}"}
            if isinstance(exc, SyntaxError) and exc.lineno is not None:
                diagnostic["line"] = exc.lineno
            diagnostics.append(diagnostic)
            nodes[path] = []
            continue
        nodes[path] = [{"name": node.name, "kind": type(node).__name__, "line": node.lineno}
                       for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
        mod = module_name(path, source_roots)
        package = mod.split(".") if mod else []
        if not path.endswith("/__init__.py"):
            package = package[:-1]
        for node in ast.walk(tree):
            wanted = []
            if isinstance(node, ast.Import):
                wanted = [alias.name for alias in node.names]
            if isinstance(node, ast.ImportFrom):
                if node.level > len(package):
                    continue
                prefix = "" if not node.level else ".".join(package[:len(package) - node.level + 1])
                base = ".".join(part for part in (prefix, node.module) if part)
                wanted = [base, *(".".join(filter(None, (base, alias.name))) for alias in node.names)]
            for target in wanted:
                parts = target.split(".")
                for end in range(1, len(parts) + 1):
                    dependency = names.get(".".join(parts[:end]))
                    if dependency and dependency != path:
                        edges.add((path, dependency))
    result = {"schema_version": 1, "task_id": task_id, "workspace_id": workspace_id(root),
              "fingerprint": fingerprint(files, omitted), "source_roots": list(source_roots),
              "nodes": nodes, "imports": sorted(edges), "diagnostics": diagnostics}
    file.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(file, dump(result))
    return {"files": len(nodes), "import_edges": len(edges), "diagnostics": diagnostics, "output": output}


def query(workspace, task_id, index, target, direction, depth):
    root = workspace_path(workspace)
    file = relative_artifact(root, task_id, index)
    fail_if(not file.is_relative_to(root / ".cer" / "tasks" / task_id), "index belongs to its task")
    invalid = "invalid graph index; rebuild it in the selected task workspace"
    try:
        data = load(file)
    except ValueError as exc:
        raise CerError(invalid) from exc
    fail_if(not isinstance(data, dict) or data.get("schema_version") != 1
            or data.get("workspace_id") != workspace_id(root) or data.get("task_id") != task_id,
            "incompatible graph or different task workspace; rebuild it in the selected task workspace")
    nodes = data.get("nodes")
    imports = data.get("imports")
    diagnostics = data.get("diagnostics")
    fail_if(not isinstance(data.get("fingerprint"), str) or not isinstance(nodes, dict)
            or not isinstance(imports, list) or not isinstance(diagnostics, list), invalid)
    for symbols in nodes.values():
        fail_if(not isinstance(symbols, list) or any(
            not isinstance(symbol, dict) or not isinstance(symbol.get("name"), str)
            for symbol in symbols
        ), invalid)
    for edge in imports:
        fail_if(not isinstance(edge, list) or len(edge) != 2 or any(
            not isinstance(endpoint, str) or endpoint not in nodes for endpoint in edge
        ), invalid)
    fail_if(data["fingerprint"] != fingerprint(*snapshot(root)), "graph index is stale; rebuild it")
    if target in nodes:
        start = [target]
    else:
        start = [name for name, symbols in nodes.items()
                 if any(symbol["name"] == target for symbol in symbols)]
    fail_if(not start, f"target not found: {target}")
    fail_if(len(start) != 1, f"ambiguous symbol; use an exact path: {start}")
    adjacent = {}
    for src, dst in imports:
        anchor, neighbor = (dst, src) if direction == "impact" else (src, dst)
        adjacent.setdefault(anchor, set()).add(neighbor)
    visited = set(start)
    result = []
    queue = deque([(start[0], [start[0]])])
    while queue:
        anchor, trail = queue.popleft()
        if len(trail) - 1 >= depth:
            continue
        for neighbor in sorted(adjacent.get(anchor, [])):
            if neighbor in visited:
                continue
            visited.add(neighbor)
            path = [*trail, neighbor]
            result.append({"file": neighbor, "distance": len(path) - 1, "path": path})
            queue.append((neighbor, path))
    return {"target": start[0], "direction": direction, "matches": result,
            "symbols": nodes[start[0]], "diagnostics": diagnostics,
            "coverage": "Python static imports only; verify consequential results in source"}
