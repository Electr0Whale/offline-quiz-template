#!/usr/bin/env python3
"""Validate a quiz JSON file and inject it into templates/quiz-template.html."""

from __future__ import annotations

import argparse
import html as html_lib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_TEMPLATE = ROOT / "templates" / "quiz-template.html"
VALID_TYPES = {"single", "single_case", "term", "short", "essay"}
RAW_HTML_RE = re.compile(r"<(br|table|thead|tbody|tr|td|th|div|span|script|img|p|ul|li|h[1-6])\b", re.I)


def validate_quiz_data(data: dict) -> int:
    if not isinstance(data, dict):
        raise ValueError("Quiz data must be a JSON object.")

    for key in ("meta", "chapters", "sections"):
        if key not in data:
            raise ValueError(f"Missing top-level field: {key!r}")

    meta = data["meta"]
    if not isinstance(meta, dict) or not str(meta.get("courseName", "")).strip():
        raise ValueError("meta.courseName must be a non-empty string.")
    if not str(meta.get("title", "")).strip():
        raise ValueError("meta.title must be a non-empty string.")

    chapters = data["chapters"]
    if not isinstance(chapters, list) or len(chapters) != len(set(chapters)):
        raise ValueError("chapters must be a list of unique strings.")
    chapter_set = set(chapters)

    sections = data["sections"]
    if not isinstance(sections, list):
        raise ValueError("sections must be a list.")

    seen_ids: set[str] = set()
    seen_sec_ids: set[str] = set()
    max_option_key = "E"

    for sec in sections:
        sec_id = sec.get("id", "")
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", sec_id):
            raise ValueError(f"Invalid section id: {sec_id!r}")
        if sec_id in seen_sec_ids:
            raise ValueError(f"Duplicate section id: {sec_id!r}")
        seen_sec_ids.add(sec_id)

        sec_type = sec.get("type", "")
        if sec_type not in VALID_TYPES:
            raise ValueError(f"Invalid section type {sec_type!r} in section {sec_id!r}")

        for q in sec.get("questions", []):
            qid = q.get("id", "")
            if not re.fullmatch(r"[a-zA-Z0-9_-]+", qid):
                raise ValueError(f"Invalid question id: {qid!r}")
            if qid in seen_ids:
                raise ValueError(f"Duplicate question id: {qid!r}")
            seen_ids.add(qid)

            if q.get("chapter") not in chapter_set:
                raise ValueError(f"Unknown chapter for {qid}: {q.get('chapter')!r}")
            if not str(q.get("stem", "")).strip():
                raise ValueError(f"Empty stem for {qid}")
            if not str(q.get("answer", "")).strip():
                raise ValueError(f"Empty answer for {qid}")

            for field in ("stem", "answer", "analysis"):
                val = str(q.get(field, "") or "")
                if RAW_HTML_RE.search(val):
                    raise ValueError(f"Raw HTML tag detected in {qid}.{field}: {val[:80]!r}")

            if sec_type in ("single", "single_case"):
                opts = q.get("options", [])
                if not isinstance(opts, list) or len(opts) < 2:
                    raise ValueError(f"{qid} must have at least 2 options.")
                keys = [o.get("key", "") for o in opts]
                if len(keys) != len(set(keys)):
                    raise ValueError(f"Duplicate option keys in {qid}: {keys}")
                if not all(re.fullmatch(r"[A-Z]", k) for k in keys):
                    raise ValueError(f"Option keys must be uppercase letters A-Z in {qid}: {keys}")
                if not all(str(o.get("text", "")).strip() for o in opts):
                    raise ValueError(f"Empty option text in {qid}")
                if q["answer"] not in keys:
                    raise ValueError(f"Answer {q['answer']!r} not in option keys {keys} for {qid}")
                for k in keys:
                    if k > max_option_key:
                        max_option_key = k

            if sec_type == "essay":
                subs = q.get("subQuestions")
                if subs is not None and (not isinstance(subs, list) or not all(str(s).strip() for s in subs)):
                    raise ValueError(f"Invalid subQuestions in {qid}")

    if max_option_key > "E":
        print(
            f"Warning: found option key {max_option_key!r} (> E). "
            "Update /^[a-eA-E]$/ in templates/quiz-template.html to support keyboard shortcuts.",
            file=sys.stderr,
        )
    return len(seen_ids)


def replace_once(pattern: str, repl, text: str, flags: int = 0) -> str:
    out, count = re.subn(pattern, repl, text, count=1, flags=flags)
    if count != 1:
        raise RuntimeError(f"Expected 1 replacement for {pattern!r}, got {count}")
    return out


def check_js_syntax(out_html: str) -> None:
    node = shutil.which("node")
    if not node:
        print("Note: node not found, skipped JS syntax check.", file=sys.stderr)
        return
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", out_html, flags=re.S | re.I)
    if len(scripts) != 2:
        raise RuntimeError(f"Expected exactly 2 <script> blocks, found {len(scripts)}")
    with tempfile.TemporaryDirectory() as tmp:
        for idx, code in enumerate(scripts, 1):
            p = pathlib.Path(tmp) / f"script_{idx}.js"
            p.write_text(code, encoding="utf-8")
            res = subprocess.run([node, "--check", str(p)], capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"JS syntax check failed on script #{idx}:\n{res.stderr}")
    print("JS syntax check passed (node --check).")


def build(
    input_path: pathlib.Path,
    output_path: pathlib.Path,
    template_path: pathlib.Path,
    title: str | None,
    storage_key: str,
    run_js_check: bool,
) -> None:
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", storage_key):
        raise ValueError(f"Invalid storage key: {storage_key!r}")

    data = json.loads(input_path.read_text(encoding="utf-8"))
    total_q = validate_quiz_data(data)

    course_title = (title or data["meta"]["courseName"]).strip()
    escaped_title = html_lib.escape(course_title, quote=True)
    js_title = json.dumps(course_title, ensure_ascii=False)

    template = template_path.read_text(encoding="utf-8")
    json_str = json.dumps(data, ensure_ascii=False)
    json_str = re.sub(r"</script", r"<\\/script", json_str, flags=re.I)

    out = replace_once(r"<title>.*?</title>", f"<title>{escaped_title}</title>", template)
    out = replace_once(
        r'(<span class="subNav-title">).*?(</span>)',
        lambda m: f"{m.group(1)}{escaped_title}{m.group(2)}",
        out,
    )
    out = replace_once(
        r'(<h2 class="h2_subject" id="courseTitle">).*?(</h2>)',
        lambda m: f"{m.group(1)}{escaped_title}{m.group(2)}",
        out,
    )
    out = replace_once(
        r'(<strong id="statTotal">)\d+(</strong>)',
        lambda m: f"{m.group(1)}{total_q}{m.group(2)}",
        out,
    )
    out = replace_once(
        r'(<strong id="statFiltered">)\d+(</strong>)',
        lambda m: f"{m.group(1)}{total_q}{m.group(2)}",
        out,
    )
    out = replace_once(
        r'const STORAGE_KEY = ".*?";',
        lambda _: f'const STORAGE_KEY = "{storage_key}";',
        out,
    )
    out = out.replace('DATA.meta.courseName || "离线刷题"', f"DATA.meta.courseName || {js_title}")
    out = replace_once(
        r"window\.QUIZ_DATA\s*=\s*\{.*?\};\s*(?=</script>)",
        lambda _: f"window.QUIZ_DATA = {json_str};\n  ",
        out,
        flags=re.S,
    )

    if run_js_check:
        check_js_syntax(out)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(out, encoding="utf-8")
    print(
        f"Built {output_path} ({total_q} questions, {len(data['chapters'])} chapters, "
        f"{len(data['sections'])} sections, storageKey={storage_key})"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a single-file offline quiz HTML.")
    parser.add_argument("-i", "--input", type=pathlib.Path, required=True, help="Path to quiz JSON file.")
    parser.add_argument("-o", "--output", type=pathlib.Path, required=True, help="Output HTML file path.")
    parser.add_argument(
        "-t", "--template", type=pathlib.Path, default=DEFAULT_TEMPLATE, help="Base HTML template path."
    )
    parser.add_argument("--title", type=str, default=None, help="Override page/sidebar course title.")
    parser.add_argument(
        "--storage-key",
        type=str,
        default="offline_quiz_state_v1",
        help="Unique localStorage key to isolate progress per course.",
    )
    parser.add_argument("--check-js", action="store_true", help="Run node --check on both <script> blocks.")
    args = parser.parse_args()

    build(
        input_path=args.input,
        output_path=args.output,
        template_path=args.template,
        title=args.title,
        storage_key=args.storage_key,
        run_js_check=args.check_js,
    )


if __name__ == "__main__":
    main()
