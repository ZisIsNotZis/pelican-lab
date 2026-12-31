#!/usr/bin/env python3
"""Build the reviewed, allowlisted 310-receipt checkpoint archive.

The script never prints response text. It rejects unexpected schemas, unsafe
paths, unpaired files, suspicious body content, and any mismatch against the
273 completed records in the previous checkpoint, with an optional full 310-record baseline.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

EXPECTED = 310
BASE_PREFIX = "work4/"
ALLOWED_EFFORTS = {"high", "none"}
ALLOWED_KEYS = {"blank", "filler", "identity", "noise", "long", "medium", "deliver", "verify", "craft", "private"}
ALLOWED_DOMAINS = {"math", "evidence", "sql", "writing", "plan"}

# Deliberately narrow indicators: explicit hidden-reasoning tags, credentials,
# local/network service addresses, and machine-specific paths. No body text is
# emitted by this tool.
RISK_PATTERNS = [
    re.compile(r"<\s*/?\s*(?:think|analysis|reasoning|scratchpad)\b", re.I),
    re.compile(r"\b(?:chain[- ]of[- ]thought|hidden reasoning|private reasoning|internal reasoning)\b", re.I),
    re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{16,})\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}", re.I),
    re.compile(r"https?://(?:localhost|127(?:\.\d{1,3}){3}|10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?::\d+)?", re.I),
    re.compile(r"(?<!\w)/(?:home|mnt|root|Users)/[A-Za-z0-9_. -]+"),
    re.compile(r"\b(?:PELICAN_HOST|OPENAI_API_KEY|ANTHROPIC_API_KEY)\s*[:=]", re.I),
]


def fail(message: str) -> None:
    raise ValueError(message)


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"invalid JSON: {path}: {type(exc).__name__}")


def receipt_base(rel: str) -> str:
    p = PurePosixPath(rel)
    parts = p.parts
    if p.is_absolute() or ".." in parts or "\\" in rel or len(parts) != 7:
        fail("unsafe receipt path")
    if parts[0] != "work4" or parts[1] not in ALLOWED_DOMAINS:
        fail("unexpected domain")
    if not re.fullmatch(r"[a-z0-9_]+", parts[2]):
        fail("unexpected task id")
    if parts[3] not in ALLOWED_EFFORTS or parts[4] not in ALLOWED_KEYS or not re.fullmatch(r"[0-9]+", parts[5]):
        fail("unexpected effort, condition, or seed")
    if parts[6] not in {"output.json", "messages.json"}:
        fail("unexpected receipt filename")
    return "/".join(parts[:-1])


def check_text(text: str, label: str) -> None:
    for pattern in RISK_PATTERNS:
        if pattern.search(text):
            fail(f"sensitive-content or reasoning-leak indicator in {label}")


def normalize_output(raw: dict, label: str) -> dict:
    if not isinstance(raw, dict) or not {"choices", "params", "usage", "seconds", "timings"}.issubset(raw):
        fail(f"incomplete response schema: {label}")
    if set(raw) - {"choices", "params", "usage", "seconds", "timings", "id", "object", "created", "model"}:
        fail(f"unexpected response field: {label}")
    choices = raw["choices"]
    if not isinstance(choices, list) or len(choices) != 1:
        fail(f"unexpected choice count: {label}")
    c = choices[0]
    if not isinstance(c, dict) or not {"finish_reason", "message"}.issubset(c) or set(c) - {"finish_reason", "message", "index"}:
        fail(f"unexpected choice schema: {label}")
    m = c["message"]
    # Only role/content are accessed; reasoning_content is deliberately not read.
    if not isinstance(m, dict) or not {"role", "content"}.issubset(m) or set(m) - {"role", "content", "reasoning_content"} or m["role"] != "assistant" or not isinstance(m["content"], str):
        fail(f"unexpected assistant message schema: {label}")
    check_text(m["content"], "assistant body")
    params = raw["params"]
    if not isinstance(params, dict) or not {"model", "temperature", "top_p", "max_tokens", "reasoning_effort", "seed"}.issubset(params) or set(params) - {"model", "temperature", "top_p", "max_tokens", "reasoning_effort", "seed", "stream"}:
        fail(f"unexpected parameter schema: {label}")
    usage = raw["usage"]
    if not isinstance(usage, dict) or not {"prompt_tokens", "completion_tokens", "total_tokens", "completion_tokens_details"}.issubset(usage) or set(usage) - {"prompt_tokens", "completion_tokens", "total_tokens", "completion_tokens_details", "prompt_tokens_details"}:
        fail(f"unexpected usage schema: {label}")
    details = usage["completion_tokens_details"]
    if not isinstance(details, dict) or "reasoning_tokens" not in details or set(details) - {"reasoning_tokens", "reasoning_wrap_up"}:
        fail(f"unexpected usage detail schema: {label}")
    timings = raw["timings"]
    timing_fields = {"prompt_ms", "predicted_ms", "cache_n", "prompt_n", "prompt_per_token_ms", "prompt_per_second", "predicted_n", "predicted_per_token_ms", "predicted_per_second", "read_ms", "read_per_second", "decode_windows", "decode_window_tokens", "draft_n", "draft_n_accepted"}
    if not isinstance(timings, dict) or not {"prompt_ms", "predicted_ms"}.issubset(timings) or set(timings) - timing_fields:
        fail(f"unexpected timing schema: {label}")
    public_params = {k: params[k] for k in ("model", "temperature", "top_p", "max_tokens", "reasoning_effort", "seed")}
    public_usage = {k: usage[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
    public_usage["completion_tokens_details"] = {"reasoning_tokens": details["reasoning_tokens"]}
    return {"choices": [{"finish_reason": c["finish_reason"], "message": {"role": m["role"], "content": m["content"]}}],
            "params": public_params, "usage": public_usage, "seconds": raw["seconds"],
            "timings": {"prompt_ms": timings["prompt_ms"], "predicted_ms": timings["predicted_ms"]}}


def normalize_messages(raw, label: str) -> list:
    if not isinstance(raw, list) or len(raw) != 1:
        fail(f"unexpected request message count: {label}")
    m = raw[0]
    if not isinstance(m, dict) or set(m) != {"role", "content"} or m["role"] != "user" or not isinstance(m["content"], str):
        fail(f"unexpected request message schema: {label}")
    check_text(m["content"], "request body")
    return raw


def canonical(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load_baseline(path: Path) -> dict[str, dict]:
    result = {}
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            fail("baseline archive CRC failure")
        for name in z.namelist():
            # The legacy archive also carries the unrelated pelican probe.
            # Import only the work4 receipt tree.
            if not name.startswith(BASE_PREFIX):
                continue
            if not name.endswith(("/output.json", "/messages.json")):
                fail("unexpected work4 baseline member")
            base = receipt_base(name)
            obj = json.loads(z.read(name))
            if name.endswith("/output.json"):
                obj = normalize_output(obj, name)
            else:
                obj = normalize_messages(obj, name)
            result[name] = obj
    outputs = {n for n in result if n.endswith("/output.json")}
    messages = {n for n in result if n.endswith("/messages.json")}
    if len(outputs) not in {273, EXPECTED}:
        fail("baseline must contain either the 273-record checkpoint or the complete 310-record checkpoint")
    if {n.rsplit("/", 1)[0] for n in outputs} != {n.rsplit("/", 1)[0] for n in messages} or len(messages) != len(outputs):
        fail("baseline output/message pairs are incomplete")
    return result


def gather(source: Path, baseline: dict[str, dict]) -> dict[str, dict]:
    result = {}
    candidates = sorted(source.glob("*/*/*/*/*/*.json"))
    for path in candidates:
        rel = "work4/" + path.relative_to(source).as_posix()
        receipt_base(rel)
        if rel in result:
            fail("duplicate receipt file")
        raw = read_json(path)
        if rel.endswith("/output.json"):
            # Failed API records are never published. They are not considered
            # receipts and their payload is not inspected or copied.
            if not isinstance(raw, dict) or "choices" not in raw:
                continue
            obj = normalize_output(raw, rel)
        else:
            obj = normalize_messages(raw, rel)
        result[rel] = obj
    expected = {n for n in baseline if n.endswith("/output.json")}
    local_outputs = {n for n in result if n.endswith("/output.json")}
    missing_old = expected - local_outputs
    if missing_old:
        fail("one or more baseline records are missing locally")
    # Existing completed records must match the public projection exactly.
    for rel, old in baseline.items():
        if canonical(result[rel]) != canonical(old):
            fail("baseline public-field mismatch")
    out_bases = {n.rsplit("/", 1)[0] for n in local_outputs}
    msg_bases = {n.rsplit("/", 1)[0] for n in result if n.endswith("/messages.json")}
    if out_bases != msg_bases:
        fail("unpaired local output and request files")
    if len(local_outputs) != EXPECTED:
        fail(f"expected exactly {EXPECTED} complete receipts; found {len(local_outputs)}")
    return result


def build(source: Path, baseline_path: Path, output: Path) -> str:
    if output.exists():
        fail("refusing to overwrite existing output archive")
    baseline = load_baseline(baseline_path)
    with zipfile.ZipFile(baseline_path) as bz:
        legacy = {n: bz.read(n) for n in bz.namelist() if n.startswith("mechanism/")}
    records = gather(source, baseline)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_name(output.name + ".tmp")
    if temp.exists():
        fail("temporary output already exists")
    try:
        with zipfile.ZipFile(temp, "x", compression=zipfile.ZIP_DEFLATED) as z:
            for name in sorted(legacy):
                z.writestr(name, legacy[name])
            for name in sorted(records):
                z.writestr(name, canonical(records[name]))
        with zipfile.ZipFile(temp) as z:
            if z.testzip() is not None or len(z.namelist()) != EXPECTED * 2 + len(legacy):
                fail("new archive integrity/count check failed")
            for name, data in legacy.items():
                if z.read(name) != data:
                    fail("legacy mechanism byte preservation failed")
            for name in z.namelist():
                if name.startswith("mechanism/"):
                    continue
                obj = json.loads(z.read(name))
                checked = normalize_output(obj, name) if name.endswith("/output.json") else normalize_messages(obj, name)
                if canonical(checked) != z.read(name):
                    fail("archive serialization check failed")
        digest = hashlib.sha256(temp.read_bytes()).hexdigest()
        temp.replace(output)
        return digest
    except Exception:
        temp.unlink(missing_ok=True)
        raise


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=Path("work4"))
    ap.add_argument("--baseline", type=Path, default=Path("checkpoint.zip"))
    ap.add_argument("--output", type=Path, default=Path("checkpoint-final.zip"))
    args = ap.parse_args()
    try:
        digest = build(args.source, args.baseline, args.output)
    except Exception as exc:
        print(f"checkpoint refused: {exc}", file=sys.stderr)
        return 2
    print(f"created {args.output}: {EXPECTED} receipts, SHA-256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
