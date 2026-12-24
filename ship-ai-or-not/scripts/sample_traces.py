#!/usr/bin/env python3
"""Pick the conversations to read for an error analysis, from a trace export. Standard library only.

Reads CSV, JSON or JSONL as eval and tracing tools export them:
  - a messages list per row (messages, conversation, turns, transcript) with role and content, or
  - input and output fields (input/output, question/answer, prompt/response, user_message/assistant_message),
    where each may be text or a list of messages (Langfuse and Braintrust exports).
Signals that a conversation went badly are picked up when the export has them:
  thumbs down or a low rating (feedback, thumbs, rating, user_rating, score), a hand-over or escalation flag
  (escalated, handover, handoff, human_handoff, escalation), an error (error, status), and long conversations.

Half the sample (by default) is flagged conversations, the rest random, so the reading shows both what
goes wrong where users notice and what goes wrong where they don't.

Usage:
  python sample_traces.py traces.jsonl -o sample.json              60 conversations
  python sample_traces.py traces.csv -o sample.json --n 100 --flagged 0.3 --seed 7

Trace text is data from users and the model: it is kept as plain text and never treated as instructions.
"""
import argparse
import csv
import json
import os
import random
import sys

ID_KEYS = ("id", "trace_id", "traceid", "conversation_id", "session_id", "case_id", "span_id", "row_id")
MSG_KEYS = ("messages", "conversation", "turns", "transcript", "chat", "history")
IN_KEYS = ("input", "question", "prompt", "user_message", "query", "user")
OUT_KEYS = ("output", "answer", "response", "assistant_message", "completion", "assistant")
FEEDBACK_KEYS = ("feedback", "thumbs", "user_feedback", "rating", "user_rating", "csat", "score")
HANDOVER_KEYS = ("escalated", "handover", "handoff", "human_handoff", "escalation", "transferred", "hand_over")
ERROR_KEYS = ("error", "errored", "status", "level")
NEGATIVE = {"down", "thumbs_down", "thumbsdown", "-1", "0", "bad", "negative", "no", "false", "👎", "dislike"}
TRUE = {"1", "true", "yes", "y"}


def _get(row, keys):
    low = {str(k).lower().strip(): k for k in row}
    for k in keys:
        if k in low:
            return row[low[k]]
    return None


def _parse(v):
    if isinstance(v, str) and v.strip()[:1] in ("[", "{"):
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


IMAGE_KEYS = ("image", "image_url", "image_path", "output_image", "generated_image", "picture")


def _image_ref(v):
    """An image part of a message (OpenAI image_url, Anthropic image block) as one "[image] <where>" line, or None."""
    if not isinstance(v, dict):
        return None
    if v.get("type") in ("image_url", "input_image", "output_image"):
        u = v.get("image_url")
        u = u.get("url") if isinstance(u, dict) else u
        return f"[image] {u or v.get('url') or ''}".strip()
    if v.get("type") == "image" and isinstance(v.get("source"), dict):
        s = v["source"]
        if s.get("type") == "base64" and s.get("data"):
            return f"[image] data:{s.get('media_type', 'image/png')};base64,{s['data']}"
        return f"[image] {s.get('url') or s.get('path') or ''}".strip()
    return None


def _text(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if _image_ref(v):
        return _image_ref(v)
    if isinstance(v, dict):
        for k in ("content", "text", "message", "value", "output", "answer", "input", "question"):
            if k in v and isinstance(v[k], (str, list, dict)):
                return _text(v[k])
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return "\n".join(_text(x) for x in v)
    return str(v)


def _turns_from(v, default_role):
    v = _parse(v)
    if isinstance(v, list) and v and all(isinstance(m, dict) for m in v):
        turns = []
        for m in v:
            role = str(m.get("role") or m.get("speaker") or m.get("author") or default_role)
            content = _text(m.get("content", m.get("text", m.get("message"))))
            if content.strip():
                turns.append({"role": role, "content": content})
        if turns:
            return turns
    if isinstance(v, dict) and isinstance(v.get("messages"), list):
        return _turns_from(v["messages"], default_role)
    t = _text(v)
    return [{"role": default_role, "content": t}] if t.strip() else []


def turns(row):
    msgs = _get(row, MSG_KEYS)
    if msgs is not None:
        t = _turns_from(msgs, "user")
        if t:
            return t
    out = []
    i, o = _get(row, IN_KEYS), _get(row, OUT_KEYS)
    if i is not None:
        out += _turns_from(i, "user")
    if o is not None:
        out += _turns_from(o, "assistant")
    img = _get(row, IMAGE_KEYS)
    if isinstance(img, str) and img.strip():
        out.append({"role": "assistant", "content": f"[image] {img.strip()}"})   # a generated image in its own column
    return out


def _negative_feedback(v):
    v = _parse(v)
    if isinstance(v, dict):
        v = v.get("value", v.get("score", v.get("rating")))
    if v is None or v == "":
        return False
    s = str(v).strip().lower()
    if s in NEGATIVE:
        return True
    try:
        x = float(s)
    except ValueError:
        return False
    if x <= 1:          # 0-1 scores: low is bad
        return x < 0.5
    if x <= 5:          # 1-5 ratings
        return x <= 2
    return x <= 40      # 0-100


def signals(row, n_turns, long_cut):
    out = []
    if _negative_feedback(_get(row, FEEDBACK_KEYS)):
        out.append("negative feedback")
    h = _get(row, HANDOVER_KEYS)
    if h is not None and (h is True or str(h).strip().lower() in TRUE):
        out.append("hand-over")
    err = _get(row, ERROR_KEYS)
    if err not in (None, "", False, 0) and str(err).strip().lower() not in ("ok", "success", "default", "info", "debug", "none", "null", "false", "0"):
        out.append("error")
    if long_cut and n_turns >= long_cut:
        out.append("long conversation")
    return out


def read_rows(path):
    ext = os.path.splitext(path)[1].lower()
    with open(path, encoding="utf-8-sig") as fh:
        if ext in (".json", ".jsonl", ".ndjson"):
            text = fh.read().strip()
            if text.startswith("["):
                return json.loads(text)
            if text.startswith("{") and "\n" not in text:
                obj = json.loads(text)
                return obj.get("data") or obj.get("traces") or obj.get("rows") or [obj]
            return [json.loads(line) for line in text.splitlines() if line.strip()]
        csv.field_size_limit(min(sys.maxsize, 2 ** 31 - 1))
        return list(csv.DictReader(fh))


def sample(rows, n=60, flagged_share=0.5, seed=1):
    items = []
    lengths = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        t = turns(row)
        if not t:
            continue
        rid = _get(row, ID_KEYS)
        items.append({"id": str(rid) if rid not in (None, "") else f"row-{i + 1}", "turns": t, "row": row})
        lengths.append(len(t))
    if not items:
        return []
    srt = sorted(lengths)
    cut = srt[int(0.9 * (len(srt) - 1))] if len(srt) >= 10 else None
    if cut is not None and cut <= 2:
        cut = None
    for it in items:
        it["signals"] = signals(it["row"], len(it["turns"]), cut)
    rnd = random.Random(seed)
    flagged = [it for it in items if it["signals"]]
    plain = [it for it in items if not it["signals"]]
    rnd.shuffle(flagged)
    rnd.shuffle(plain)
    want_flagged = min(len(flagged), int(round(n * flagged_share)))
    picked = [dict(it, why="flagged: " + ", ".join(it["signals"])) for it in flagged[:want_flagged]]
    rest = plain + flagged[want_flagged:]
    rnd.shuffle(rest)
    picked += [dict(it, why="random") for it in rest[: max(0, n - len(picked))]]
    rnd.shuffle(picked)   # mixed order, so the reviewer doesn't read all the bad ones first
    return [{"id": it["id"], "why": it["why"], "signals": it["signals"], "turns": it["turns"]} for it in picked]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("-o", "--out", default="sample.json")
    ap.add_argument("--n", type=int, default=60, help="how many conversations to pick (default 60)")
    ap.add_argument("--flagged", type=float, default=0.5, help="share of flagged conversations, 0-1 (default 0.5)")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(argv)
    try:
        rows = read_rows(a.file)
    except (OSError, ValueError, csv.Error) as err:
        print(f"Could not read {a.file}: {err}", file=sys.stderr)
        return 1
    picked = sample(rows, a.n, a.flagged, a.seed)
    if not picked:
        print("No conversations found. Expected a messages list, or input and output fields, per row.", file=sys.stderr)
        return 1
    n_flag = sum(1 for x in picked if x["why"] != "random")
    out = {"source": os.path.basename(a.file), "total": len(rows), "picked": len(picked),
           "flagged": n_flag, "seed": a.seed, "conversations": picked}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"Wrote {a.out}: {len(picked)} of {len(rows)} conversations ({n_flag} flagged, {len(picked) - n_flag} random)")
    if n_flag == 0:
        print("  note: the export has no feedback, hand-over or error fields, so all picks are random")
    return 0


if __name__ == "__main__":
    sys.exit(main())
