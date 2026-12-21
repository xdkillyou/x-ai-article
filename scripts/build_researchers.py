#!/usr/bin/env python3
"""Parse researchers/*.md into data/researchers.json (standard library only).

Usage: python3 scripts/build_researchers.py

Report format: see docs/researcher-spec.md.
Deterministic: running it twice on the same Markdown files gives byte-identical output.
Engagement numbers (views, likes, retweets, bookmarks, replies, shares) are never read or written.
Does not touch data/top10.json.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "researchers")
ACC_PATH = os.path.join(SRC_DIR, "accounts.json")
OUT_PATH = os.path.join(ROOT, "data", "researchers.json")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_to_(\d{4}-\d{2}-\d{2})-ai-researchers\.md$")
URL_RE = re.compile(r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status(?:es)?/(\d+)")
METRIC_GUARD = re.compile(r"(曝光|瀏覽|觀看|書籤|轉推|點讚|按讚|讚數|impressions?|views?|likes?|bookmarks?|retweets?|reposts?)\s*[:：]?\s*\d", re.I)
METRIC_KEY = re.compile(r"metric|view|like|retweet|repost|bookmark|impression|reply_count|share", re.I)


def bullet(line):
    m = re.match(r"^(\s*)[-*+]\s+(.*)$", line)
    if not m:
        return None
    indent = len(m.group(1).replace("\t", "    "))
    body = m.group(2).strip()
    lm = re.match(r"^\**\s*([^:：]{1,20}?)\s*\**\s*[:：]\s*(.*)$", body)
    if lm:
        return indent, lm.group(1).strip(), lm.group(2).strip()
    return indent, None, body


def parse_file(path, accounts, warnings):
    fname = os.path.basename(path)
    m = FILENAME_RE.match(fname)
    if not m:
        warnings.append("%s: 檔名格式不符" % fname)
        return None
    start, end = m.group(1), m.group(2)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if METRIC_GUARD.search(text):
        warnings.append("%s: 疑似含互動數字" % fname)
    lines = text.splitlines()
    title = next((ln[2:].strip() for ln in lines if ln.startswith("# ")), fname)
    note = None
    nm = re.search(r"統計到\s*(\d{1,2}/\d{1,2})", title)
    if nm:
        note = "統計到 " + nm.group(1)

    summary = None
    posts = []
    section = None
    cur = None
    in_learn = False
    for ln in lines:
        h2 = re.match(r"^##(?!#)\s+(.*)$", ln)
        if h2:
            section = h2.group(1).strip()
            cur = None
            continue
        h3 = re.match(r"^###(?!#)\s+(.*)$", ln)
        if h3 and section and "收錄" in section:
            head = h3.group(1).strip()
            am = re.search(r"@([A-Za-z0-9_]{1,15})", head)
            nm2 = re.search(r"[｜|]\s*(.+)$", head)
            cur = {"handle": am.group(1) if am else None, "name": nm2.group(1).strip() if nm2 else None,
                   "org": None, "language": None, "url": None, "post_id": None, "datetime": None,
                   "type": None, "form": None, "summary": None, "why": None, "learn": [], "limit": None}
            posts.append(cur)
            in_learn = False
            continue
        if section and "說明" in section and ln.strip() and summary is None:
            summary = ln.strip()
            continue
        if cur is None or not ln.strip():
            continue
        b = bullet(ln)
        if b is None:
            continue
        indent, label, value = b
        if in_learn and indent > 0:
            cur["learn"].append(value if label is None else label + "：" + value)
            continue
        in_learn = False
        if label is None:
            continue
        if label == "所屬單位":
            cur["org"] = value
        elif label == "語言":
            cur["language"] = value
        elif label in ("原文連結", "連結"):
            um = URL_RE.search(value)
            if um:
                cur["url"] = "https://x.com/%s/status/%s" % (um.group(1), um.group(2))
                cur["post_id"] = um.group(2)
        elif label == "發文時間":
            dm = re.search(r"(\d{4}-\d{2}-\d{2})[ T](\d{1,2}):(\d{2})", value)
            cur["datetime"] = "%s %02d:%s" % (dm.group(1), int(dm.group(2)), dm.group(3)) if dm else value
        elif label == "類型":
            cur["type"] = value
        elif label == "形式":
            cur["form"] = value
        elif label == "簡單總結":
            cur["summary"] = value
        elif label == "為什麼記錄":
            cur["why"] = value
        elif label == "可以學到什麼":
            in_learn = True
            if value:
                cur["learn"].append(value)
        elif label == "內容限制":
            cur["limit"] = value

    for p in posts:
        who = "%s @%s" % (fname, p["handle"])
        for k in ("handle", "name", "org", "language", "url", "datetime", "type", "summary", "why"):
            if not p[k]:
                warnings.append("%s: 缺少 %s" % (who, k))
        if not p["learn"]:
            warnings.append("%s: 缺少 可以學到什麼" % who)
        if p["type"] not in ("建議", "研究"):
            warnings.append("%s: 類型必須是 建議 或 研究" % who)
        acc = accounts.get((p["handle"] or "").lower())
        if not acc:
            warnings.append("%s: 不在主名單內" % who)
        else:
            if p["name"] != acc["name"]:
                warnings.append("%s: 姓名和名單不同（%s / %s）" % (who, p["name"], acc["name"]))
            if p["org"] != acc["org"]:
                warnings.append("%s: 單位和名單不同（%s / %s）" % (who, p["org"], acc["org"]))
        p["is_article"] = bool(p["form"] and "Article" in p["form"])
        p["date"] = p["datetime"][:10] if p["datetime"] else None
    if not posts and "本期沒有符合的貼文" not in text:
        warnings.append("%s: 沒有貼文，也沒有寫「本期沒有符合的貼文」" % fname)
    posts.sort(key=lambda p: p["datetime"] or "")
    return {"id": "%s_to_%s" % (start, end), "file": "researchers/" + fname, "title": title,
            "start": start, "end": end, "note": note, "summary": summary, "posts": posts}


def main():
    warnings = []
    with open(ACC_PATH, encoding="utf-8") as f:
        acc_data = json.load(f)
    accounts = {a["handle"].lower(): a for a in acc_data["accounts"]}
    periods = []
    for path in sorted(glob.glob(os.path.join(SRC_DIR, "*-ai-researchers.md"))):
        p = parse_file(path, accounts, warnings)
        if p:
            periods.append(p)
    periods.sort(key=lambda p: (p["start"], p["end"]))
    out = {"accounts": acc_data["accounts"], "periods": periods}
    data = json.dumps(out, ensure_ascii=False, indent=2) + "\n"

    def walk(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if METRIC_KEY.search(k):
                    warnings.append("輸出含疑似互動數字欄位：%s%s" % (path, k))
                walk(v, path + k + ".")
        elif isinstance(o, list):
            for v in o:
                walk(v, path)
    walk(out)
    if METRIC_GUARD.search(data):
        warnings.append("輸出疑似含互動數字")
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    old = None
    if os.path.exists(OUT_PATH):
        with open(OUT_PATH, encoding="utf-8") as f:
            old = f.read()
    if old != data:
        with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
    total = sum(len(p["posts"]) for p in periods)
    print("已寫入 %s：%d 期，共 %d 篇%s" % (os.path.relpath(OUT_PATH, ROOT), len(periods), total,
                                    "" if old != data else "（內容沒有變）"))
    for p in periods:
        print("  %s：%d 篇" % (p["id"], len(p["posts"])))
    for w in warnings:
        print("警告：" + w, file=sys.stderr)
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
