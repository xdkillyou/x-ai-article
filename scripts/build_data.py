#!/usr/bin/env python3
"""Parse top10/*.md reports into data/top10.json (standard library only).

Usage: python3 scripts/build_data.py

Report format: see docs/selection-spec.md section 9.
Deterministic: running it twice on the same Markdown files gives byte-identical output.
Engagement numbers (views, likes, retweets, bookmarks, replies, shares) are never read or written.
Missing values are kept as null; nothing is invented.
"""
import calendar
import glob
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "top10")
OUT_PATH = os.path.join(ROOT, "data", "top10.json")

CRITERIA = {
    "C1": "可執行", "C2": "可重現", "C3": "實用效益", "C4": "新穎",
    "C5": "清晰", "C6": "可信", "C7": "時效",
}
SUBCATS = {
    "A1": "工具與實測", "A2": "提示詞與技巧", "A3": "工作流與 agent 自動化", "A4": "學習資源整理",
    "B1": "行銷與內容", "B2": "遊戲、3D 與影像", "B3": "設計與介面", "B4": "其他應用領域",
}
LANG_MAP = [
    (re.compile(r"簡體中文|簡体中文|简体中文|簡中|简中|簡體|简体|zh[-_]?cn", re.I), "簡中"),
    (re.compile(r"繁體中文|繁体中文|繁中|zh[-_]?tw", re.I), "繁中"),
    (re.compile(r"日文|日語|日语|日本語|japanese", re.I), "日文"),
    (re.compile(r"英文|英語|英语|english", re.I), "英文"),
]
FIELD_LABELS = [
    ("summary", re.compile(r"^(簡單總結|简单总结|總結|一句話重點)$")),
    ("why", re.compile(r"^(為什麼入選|为什么入选)$")),
    ("criteria", re.compile(r"^(符合準則|符合准则)$")),
    ("score", re.compile(r"^(評分|评分)$")),
    ("learn", re.compile(r"^(可以學到什麼|可以学到什么|學到什麼)$")),
    ("limit", re.compile(r"^(內容限制|内容限制|備註|备注)$")),
    ("category", re.compile(r"^(分類|分类)$")),
]
URL_RE = re.compile(r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status(?:es)?/(\d+)")
DATE_RE = re.compile(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T](\d{1,2}):(\d{2}))?")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_to_(\d{4}-\d{2}-\d{2})")
# Guard: a line that looks like an engagement number must never reach the output.
METRIC_GUARD = re.compile(r"(曝光|瀏覽|觀看|書籤|轉推|點讚|按讚|讚數|impressions?|views?|likes?|bookmarks?|retweets?|reposts?)\s*[:：]?\s*\d", re.I)


def norm(s):
    return unicodedata.normalize("NFKC", s).strip()


def strip_md(s):
    s = re.sub(r"\[([^\]]*)\]\(([^)]*)\)", lambda m: m.group(1), s)
    return s.replace("**", "").strip()


def norm_language(text):
    if not text:
        return None
    t = norm(text)
    for rx, label in LANG_MAP:
        if rx.search(t):
            return label
    return None


def split_sections(lines):
    sections = [(None, [])]
    in_code = False
    for ln in lines:
        if ln.strip().startswith("```"):
            in_code = not in_code
        m = None if in_code else re.match(r"^##(?!#)\s+(.*)$", ln)
        if m:
            sections.append((m.group(1).strip(), []))
        else:
            sections[-1][1].append(ln)
    return sections


def period_from_file(path, text):
    name = os.path.basename(path)
    m = FILENAME_RE.match(name)
    if m:
        return m.group(1), m.group(2)
    mon = re.search(r"統計月份[:：]?\s*(\d{4})-(\d{2})(?![-\d])", norm("\n".join(text.splitlines()[:15])))
    if mon:
        y, mo = int(mon.group(1)), int(mon.group(2))
        return "%04d-%02d-01" % (y, mo), "%04d-%02d-%02d" % (y, mo, calendar.monthrange(y, mo)[1])
    return None, None


def extract_summary(sections):
    for heading, body in sections:
        if heading and re.search(r"總結|总结|小結|本期觀察", heading):
            paras = [strip_md(re.sub(r"^[-*]\s+", "", ln.strip())) for ln in body if ln.strip() and not ln.strip().startswith("```")]
            return "\n".join(paras) or None
    return None


def bullet(line):
    """Return (indent, label_or_None, value) for a bullet line, else None."""
    m = re.match(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$", line)
    if not m:
        return None
    indent = len(m.group(1).replace("\t", "    "))
    body = m.group(2).strip()
    lm = re.match(r"^\**\s*([^:：]{1,20}?)\s*\**\s*[:：]\s*(.*)$", body)
    if lm:
        return indent, norm(lm.group(1)).replace("**", ""), lm.group(2).strip()
    return indent, None, body


def empty_post():
    return {"rank": None, "author": None, "url": None, "post_id": None, "date": None, "datetime": None,
            "language": None, "is_article": False, "category": None, "category_name": None,
            "subcategory": None, "subcategory_name": None, "summary": None, "why": None,
            "criteria": [], "score": None, "learn": [], "limit": None}


def parse_post(heading, body, warnings, fname):
    h = norm(heading)
    post = empty_post()
    rm = re.match(r"^#?\s*(\d+)\s*[.、:：)）]?\s*(.*)$", h)
    rest = h
    if rm:
        post["rank"] = int(rm.group(1))
        rest = rm.group(2)
    am = re.search(r"@([A-Za-z0-9_]{1,15})", rest)
    if am:
        post["author"] = am.group(1)
    for paren in re.findall(r"[（(]([^）)]*)[）)]", rest):
        post["language"] = norm_language(paren)
        if post["language"]:
            break
    if re.search(r"article|長文|长文", rest, re.I):
        post["is_article"] = True

    current = None
    field_indent = 0
    for ln in body:
        if not ln.strip():
            continue
        bp = bullet(ln)
        if bp is None:
            if current and current != "learn" and not ln.lstrip().startswith("#"):
                post[current] = ((post[current] or "") + " " + strip_md(ln.strip())).strip()
            continue
        indent, label, value = bp
        if current == "learn" and indent > field_indent:
            item = strip_md(value if label is None else (label + "：" + value))
            if item:
                post["learn"].append(item)
            continue
        current = None
        if label is not None and re.match(r"^(連結|链接|網址|鏈接|link|url|貼文連結)", label, re.I):
            um = URL_RE.search(value)
            if um:
                post["url"] = "https://x.com/%s/status/%s" % (um.group(1), um.group(2))
                post["post_id"] = um.group(2)
                post["author"] = post["author"] or um.group(1)
            continue
        if label is not None and re.match(r"^(發文|發布|發表|日期|posted)", label, re.I):
            dm = DATE_RE.search(norm(value))
            if dm:
                post["date"] = "%04d-%02d-%02d" % (int(dm.group(1)), int(dm.group(2)), int(dm.group(3)))
                if dm.group(4) is not None:
                    post["datetime"] = "%s %02d:%s" % (post["date"], int(dm.group(4)), dm.group(5))
            continue
        if label is not None and re.match(r"^(語言|语言|lang)", label, re.I):
            post["language"] = norm_language(value) or post["language"]
            continue
        matched = False
        for field, rx in FIELD_LABELS:
            if label is not None and rx.match(label):
                matched = True
                v = strip_md(value)
                if field == "criteria":
                    post["criteria"] = [c for c in re.findall(r"C[1-7]", norm(v).upper())]
                elif field == "score":
                    sm = re.search(r"\d+", norm(v))
                    post["score"] = int(sm.group(0)) if sm else None
                elif field == "category":
                    cm = re.match(r"^\s*([AB][1-4])", norm(v).upper())
                    if cm:
                        code = cm.group(1)
                        post["subcategory"] = code
                        post["subcategory_name"] = SUBCATS.get(code)
                        post["category"] = code[0]
                        post["category_name"] = "用法" if code[0] == "A" else "應用"
                elif field == "learn":
                    field_indent = indent
                    current = "learn"
                    if v:
                        post["learn"].append(v)
                else:
                    post[field] = v or None
                    current = field
                break
        if not matched and post["url"] is None:
            um = URL_RE.search(value)
            if um:
                post["url"] = "https://x.com/%s/status/%s" % (um.group(1), um.group(2))
                post["post_id"] = um.group(2)

    post["criteria"] = [{"code": c, "name": CRITERIA[c]} for c in sorted(set(post["criteria"]))]
    for f in ("rank", "author", "url", "summary", "why", "category"):
        if post[f] is None:
            warnings.append("%s: 第 %s 則缺少 %s" % (fname, post["rank"], f))
    if not post["learn"]:
        warnings.append("%s: 第 %s 則缺少「可以學到什麼」" % (fname, post["rank"]))
    for f in ("summary", "why", "limit"):
        if post[f] and METRIC_GUARD.search(norm(post[f])):
            warnings.append("%s: 第 %s 則的 %s 疑似含互動數字，請改掉" % (fname, post["rank"], f))
    for item in post["learn"]:
        if METRIC_GUARD.search(norm(item)):
            warnings.append("%s: 第 %s 則的「可以學到什麼」疑似含互動數字，請改掉" % (fname, post["rank"]))
    return post


def parse_file(path, warnings):
    with open(path, encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    fname = os.path.basename(path)
    lines = text.split("\n")
    sections = split_sections(lines)
    title = next((m.group(1).strip() for m in (re.match(r"^#\s+(.*)$", ln) for ln in lines) if m), None)
    start, end = period_from_file(path, text)
    summary = extract_summary(sections)
    if summary is None:
        warnings.append("%s: 找不到「總結」段落" % fname)
    posts = []
    top_bodies = [b for hd, b in sections if hd and re.search(r"top|前\s*\d+|排行|榜", hd, re.I)]
    for body in top_bodies:
        blocks, cur = [], None
        for ln in body:
            m = re.match(r"^###(?!#)\s+(.*)$", ln)
            if m:
                cur = [m.group(1).strip(), []]
                blocks.append(cur)
            elif cur is not None:
                cur[1].append(ln)
        for heading, blines in blocks:
            if re.match(r"^#?\s*\d+", norm(heading)) or "@" in heading:
                posts.append(parse_post(heading, blines, warnings, fname))
    if not posts:
        warnings.append("%s: 找不到任何貼文" % fname)
    posts.sort(key=lambda p: (p["rank"] is None, p["rank"] or 0))
    return {"id": "%s_to_%s" % (start, end) if start and end else os.path.splitext(fname)[0],
            "file": "top10/" + fname, "title": title, "start": start, "end": end,
            "summary": summary, "posts": posts}


def main():
    warnings = []
    files = sorted(glob.glob(os.path.join(SRC_DIR, "*.md")))
    periods = [parse_file(p, warnings) for p in files]
    periods.sort(key=lambda p: (p["start"] or "", p["end"] or "", p["file"]))
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    data = json.dumps(periods, ensure_ascii=False, indent=2) + "\n"
    old = None
    if os.path.exists(OUT_PATH):
        with open(OUT_PATH, encoding="utf-8") as f:
            old = f.read()
    if old != data:
        with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
    total = sum(len(p["posts"]) for p in periods)
    print("已寫入 %s：%d 期，共 %d 則%s" % (os.path.relpath(OUT_PATH, ROOT), len(periods), total,
                                    "" if old != data else "（內容沒有變）"))
    for w in warnings:
        print("警告：" + w, file=sys.stderr)
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
