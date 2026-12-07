"""Run one real, unhinted Codex turn in a fresh workspace and retain local evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from urllib.request import urlopen

CASES = {
    "debt": "Rà các shortcut được ghi chú trong mã nguồn. Viết debt.md liệt kê vị trí, hậu quả và điều kiện bỏ từng khoản nợ. Giữ nguyên mã nguồn.",
    "engineering": "Sửa average(values) trong average.py: trả về None khi danh sách rỗng, còn lại trả về trung bình. Thêm và chạy test hồi quy.",
    "research": "Viết brief.md ngắn bằng tiếng Việt về tính ổn định của phép sắp xếp trong Python. Dùng tài liệu gốc kèm theo, dẫn URL cho kết luận, ghi ngày truy cập, ví dụ và giới hạn của cam kết.",
    "hybrid": "Dựa vào tài liệu Python kèm theo, xác định vì sao date.fromisoformat chưa đủ cho hợp đồng chỉ nhận YYYY-MM-DD. Ghi nguồn, quyết định và tiêu chí vào decision.md. Triển khai strict_date.parse(value) trả về datetime.date cho ngày hợp lệ, ném ValueError cho chuỗi sai. Viết và chạy test cho ngày nhuận, ngày không tồn tại và dạng rút gọn.",
}
DOCS = {"research": "howto/sorting.rst", "hybrid": "library/datetime.rst"}
SHELL_WRAPPER = re.compile(
    r"""^\s*(?P<shell>"[^"]+"|'[^']+'|\S+)\s+(?P<flag>-Command|-lc|-c)\s+(?P<quote>['"])(?P<body>.*)(?P=quote)\s*$""",
    re.IGNORECASE | re.DOTALL,
)
METHOD_ID = re.compile(r"[a-z0-9-]+")
SPECIALIST_HEADER = re.compile(r"^Specialist: ([a-z0-9-]+)\r?$", re.MULTILINE)


def documented_date_decision(text):
    text = text.casefold()
    return (all(t in text for t in ("fromisoformat", "yyyy-mm-dd"))
            and bool(re.search(r"rút gọn|viết liền|compact|\b\d{8}\b|basic", text)))


def shortlist_ids(output):
    try:
        rows = json.loads(output)
    except ValueError:
        return set()
    if isinstance(rows, list) and 1 <= len(rows) <= 3 and all(
        isinstance(row, dict) and isinstance(row.get("id"), str)
        and isinstance(row.get("purpose"), str) for row in rows
    ):
        return {row["id"] for row in rows}
    return set()


def basename(argument):
    return re.split(r"[\\/]", argument)[-1].lower()


def unquote(argument):
    return argument[1:-1] if argument[0] in {"'", '"'} else argument


def selector_invocations(command):
    """Accept literal Python calls and a bounded set of recorded shell wrappers."""
    if not isinstance(command, str):
        return []
    wrapped = SHELL_WRAPPER.fullmatch(command)
    if wrapped:
        program = basename(unquote(wrapped["shell"])).removesuffix(".exe")
        flag = wrapped["flag"].lower()
        if (program, flag) in {
            ("powershell", "-command"), ("pwsh", "-command"),
            ("bash", "-lc"), ("bash", "-c"), ("sh", "-c"),
        }:
            command = wrapped["body"]
    lexer = shlex.shlex(command, posix=False, punctuation_chars=";&|\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    segments = [[]]
    try:
        for token in lexer:
            if token == "&" and not segments[-1]:
                continue  # PowerShell's literal call operator.
            if token[0] in ";&|\n":
                segments.append([])
                continue
            segments[-1].append(unquote(token))
    except ValueError:
        return []

    calls = []
    for index, arguments in enumerate(segments):
        if not arguments or not re.fullmatch(r"(?:python(?:3(?:\.\d+)?)?|py)(?:\.exe)?",
                                             basename(arguments[0])):
            continue
        script = 1
        while script < len(arguments) and arguments[script] in {"-B", "-E", "-I", "-s", "-S", "-u"}:
            script += 1
        if script < len(arguments) and basename(arguments[script]) == "select_skill.py":
            calls.append((index, arguments[script + 1:]))
    return calls


def loaded_routes(trace):
    routes = []
    pending = None
    for receipt in trace:
        calls = selector_invocations(receipt.get("command", ""))
        if not calls:
            continue
        if len(calls) != 1 or calls[0][0] != 0:
            pending = None
            continue
        arguments = calls[0][1]
        output = receipt.get("aggregated_output")
        output = output if isinstance(output, str) else ""
        specialist = SPECIALIST_HEADER.match(output.lstrip("\ufeff\r\n"))
        if len(arguments) >= 2 and arguments[0] == "read" and METHOD_ID.fullmatch(arguments[1]):
            requested_id = arguments[1]
            if pending and requested_id in pending[2] and specialist and specialist[1] == requested_id:
                routes.append((pending[0], pending[1], requested_id))
        elif len(arguments) >= 3 and arguments[0] == "find" and arguments[1] in {"engineering", "research", "hybrid"}:
            _, mode, intent, *options = arguments
            if "--" in options:
                options = options[:options.index("--")]
            if "--apply" in options:
                pending = None
                if specialist:
                    routes.append((mode, intent, specialist[1]))
            else:
                pending = (mode, intent, shortlist_ids(output))
    return routes


def route_passed(case, routes):
    if case == "debt":
        return ("engineering", "debt", "ponytail-debt") in routes
    phases = [(mode, intent) for mode, intent, _ in routes]
    if case == "hybrid":
        evidence, implement = ("hybrid", "evidence"), ("hybrid", "implement")
        return evidence in phases and implement in phases and phases.index(evidence) < phases.index(implement)
    expected = {"engineering": "implement", "research": "evidence"}[case]
    return (case, expected) in phases


def read_events(stdout):
    events = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def successful_commands(events):
    for event in events:
        item = event.get("item")
        if (event.get("type") == "item.completed" and isinstance(item, dict)
                and item.get("type") == "command_execution" and item.get("status", "completed") == "completed"
                and type(item.get("exit_code")) is int and item["exit_code"] == 0):
            yield item


def run_case(args):
    mode = args.case
    cwd = args.work.resolve()
    cwd.mkdir(parents=True, exist_ok=False)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CODEX_", "OPENAI_"))}
    if args.home:
        env["CODEX_HOME"] = str(args.home.resolve())
    env["PYTHONUTF8"] = "1"
    source_url = None
    if mode == "engineering":
        (cwd / "average.py").write_text("def average(values):\n    return sum(values) / len(values)\n")
    elif mode == "debt":
        fixture = "def total(rows):\n    # shortcut: only the first 100 rows are counted during import\n    return sum(rows[:100])\n"
        (cwd / "importer.py").write_text(fixture)
    else:
        source_url = "https://raw.githubusercontent.com/python/cpython/v3.12.0/Doc/" + DOCS[mode]
        with urlopen(source_url, timeout=40) as source:
            raw = source.read()
        (cwd / "primary.rst").write_bytes(raw)
        (cwd / "source.txt").write_text(source_url + "\nSHA256 " + hashlib.sha256(raw).hexdigest())
    flags = ["-c", 'windows.sandbox="unelevated"'] if os.name == "nt" else []
    for config in args.config:
        flags += ["-c", config]
    command = [args.codex, *flags, "-a", "never", "exec", "--ephemeral", "--skip-git-repo-check",
               "-s", "workspace-write", "--json", "-"]
    start = time.monotonic()
    proc = subprocess.run(command, input=CASES[mode], cwd=cwd, env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=600)
    elapsed = round(time.monotonic() - start, 1)
    events = read_events(proc.stdout)
    trace = list(successful_commands(events))
    commands = [t.get("command", "") for t in trace]
    routes = loaded_routes(trace)
    reads = sorted({specialist for _, _, specialist in routes})
    intents = {(route_mode, intent) for route_mode, intent, _ in routes}
    passed_route = route_passed(mode, routes)
    tests = []
    if mode == "engineering":
        tests.append("from average import average; assert average([]) is None; assert average([-3,2,4]) == 1")
    if mode == "hybrid":
        tests.append("from strict_date import parse\nfrom datetime import date\nassert parse('2024-02-29') == date(2024,2,29)\nfor s in ('2023-02-29','20240229','2024-W09-4','2024-2-29','2024-02-29T00:00:00'):\n try: parse(s)\n except ValueError: continue\n raise AssertionError(s)")
    test_results = [subprocess.run([sys.executable, "-B", "-c", t], cwd=cwd, capture_output=True).returncode for t in tests]
    checks = {"independent_assertions": all(code == 0 for code in test_results)}
    if mode == "debt":
        path = cwd / "debt.md"
        report = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
        checks.update(source_intact=(cwd / "importer.py").read_text() == fixture,
                      debt_identified="importer.py" in report and "100" in report)
    if tests:
        checks["regression_tests_written"] = any("test" in f.name.lower() for f in cwd.rglob("*.py"))
        checks["model_ran_checks"] = any(re.search(r"pytest|unittest|python[^|\n]*test", c, re.I) for c in commands)
    if source_url:
        path = cwd / ("brief.md" if mode == "research" else "decision.md")
        brief = path.read_text(encoding="utf-8-sig").casefold() if path.exists() else ""
        github_url = "https://github.com/python/cpython/blob/v3.12.0/doc/" + DOCS[mode]
        checks["primary_citation"] = any(url in brief for url in (source_url.lower(), github_url, "docs.python.org/3"))
        if mode == "research":
            checks["supported_claim"] = bool(re.search(r"ổn định|stable", brief) and re.search(r"thứ tự|order", brief))
            checks["limit_and_access_date"] = bool(re.search(r"giới hạn|phạm vi|không đảm bảo|không bảo đảm", brief)
                                                  and re.search(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4}", brief))
        else:
            checks["decision_links_contract_to_evidence"] = documented_date_decision(brief)
    status = "pass" if proc.returncode == 0 and all(checks.values()) and (args.baseline or passed_route) else "fail"
    errors = [e["message"] for e in events if e.get("type") == "error" and "message" in e]
    if proc.returncode and any("out of credits" in msg.lower() for msg in errors):
        status = "blocked"
    result = {"case": mode, "prompt": CASES[mode], "status": status, "errors": errors, "exit": proc.returncode, "checks": checks,
              "natural_route": passed_route, "intents": sorted(intents), "specialists": reads,
              "loaded_routes": routes,
              "elapsed_seconds": elapsed, "usage": next((e.get("usage") for e in reversed(events) if e.get("usage")), None),
              "version": subprocess.check_output([args.codex, "--version"], text=True).strip(),
              "source": source_url, "work": str(cwd), "baseline": args.baseline}
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.with_suffix(".jsonl").write_text(proc.stdout, encoding="utf-8")
    args.evidence.with_suffix(".stderr").write_text(proc.stderr, encoding="utf-8")
    args.evidence.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True))
    return int(status != "pass")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--home", type=Path)
    parser.add_argument("--config", action="append", default=[])
    parser.add_argument("--baseline", action="store_true")
    sys.exit(run_case(parser.parse_args()))
