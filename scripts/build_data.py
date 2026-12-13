#!/usr/bin/env python3
"""Parse top10/*.md reports into data/top10.json (standard library only).

Usage: python3 scripts/build_data.py

Deterministic: running it twice on the same Markdown files produces byte-identical output.
Missing values and values written as 拿不到 are kept as null; nothing is invented.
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

MISSING_WORDS = {"", "-", "—", "–", "n/a", "na", "null", "none", "不明", "無", "未知"}
MISSING_MARKERS = ("拿不到", "取不到", "讀不到", "沒拿到", "無法取得")

LANG_MAP = [
    (re.compile(r"簡體中文|簡体中文|简体中文|簡中|简中|簡體|简体|zh[-_]?cn", re.I), "簡中"),
    (re.compile(r"繁體中文|繁体中文|繁中|zh[-_]?tw", re.I), "繁中"),
    (re.compile(r"日文|日語|日语|日本語|japanese", re.I), "日文"),
    (re.compile(r"英文|英語|英语|english", re.I), "英文"),
]

FIELD_LABELS = [
    ("point", re.compile(r"^(一句話重點|一句話|重點|內容重點|內容)$")),
    ("why_viral", re.compile(r"^(為什麼會紅|為什麼紅|為何會紅|為什麼爆|爆紅原因|會紅的原因)$")),
    ("how_to_borrow", re.compile(r"^(盈綜可以怎麼借|可以怎麼借|怎麼借|可以借的格式|可借用的格式|可借格式|借格式|可借用)$")),
    ("note", re.compile(r"^(備註|备注|補充)$")),
]
LINK_LABELS = ("連結", "链接", "網址", "鏈接", "link", "url", "貼文連結")

URL_RE = re.compile(r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status(?:es)?/(\d+)")
ANY_URL_RE = re.compile(r"https?://[^\s)\]<>]+")
DATE_RE = re.compile(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T](\d{1,2}):(\d{2}))?")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_to_(\d{4}-\d{2}-\d{2})")
METRIC_WORDS = r"曝光|瀏覽|觀看|讚|書籤|收藏|轉推|likes?|views?|bookmarks?"


def norm(s):
    return unicodedata.normalize("NFKC", s).strip()


def strip_md(s):
    s = re.sub(r"\[([^\]]*)\]\(([^)]*)\)",
               lambda m: m.group(2) if m.group(1).strip() in ("連結", "链接", "鏈接", "link") else m.group(1), s)
    s = s.replace("**", "")
    return s.strip()


def parse_number(raw):
    """int or None. Understands 1,234 / 1.2萬 / 3.4M / 5千; 拿不到 or missing -> None."""
    if raw is None:
        return None
    t = norm(raw).replace(",", "").replace(" ", "").strip("()（）")
    if t.lower() in MISSING_WORDS or any(w in t for w in MISSING_MARKERS):
        return None
    m = re.match(r"^(\d+(?:\.\d+)?)(萬|万|億|亿|千|[kKmM])?", t)
    if not m:
        return None
    num = float(m.group(1))
    mult = {"萬": 10**4, "万": 10**4, "億": 10**8, "亿": 10**8, "千": 10**3,
            "k": 10**3, "K": 10**3, "m": 10**6, "M": 10**6}.get(m.group(2), 1)
    return int(round(num * mult))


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
    head = norm("\n".join(text.splitlines()[:15]))
    rng = re.search(r"(\d{4}-\d{2}-\d{2}).{0,8}?[～~\-–—至到].{0,8}?(\d{4}-\d{2}-\d{2})", head)
    if rng:
        return rng.group(1), rng.group(2)
    mon = re.search(r"統計月份[:：]?\s*(\d{4})-(\d{2})(?![-\d])", head) or \
        re.search(r"(\d{4})\s*年\s*(\d{1,2})\s*月", head)
    if mon:
        y, mo = int(mon.group(1)), int(mon.group(2))
        return "%04d-%02d-01" % (y, mo), "%04d-%02d-%02d" % (y, mo, calendar.monthrange(y, mo)[1])
    m2 = re.match(r"^(\d{4})-(\d{2})-", name)
    if m2:
        y, mo = int(m2.group(1)), int(m2.group(2))
        return "%04d-%02d-01" % (y, mo), "%04d-%02d-%02d" % (y, mo, calendar.monthrange(y, mo)[1])
    return None, None


def extract_summary(sections):
    for heading, body in sections:
        if heading and re.search(r"總結|总结|小結|本期觀察", heading):
            paras = []
            for ln in body:
                t = ln.strip()
                if t.startswith("```"):
                    continue
                if t:
                    paras.append(strip_md(re.sub(r"^[-*]\s+", "", t)))
            return "\n".join(paras) or None
    return None


METRIC_PATTERNS = {
    "views": r"(?:曝光數|曝光|瀏覽數|瀏覽|觀看數|觀看|impressions?|views?)\s*[:：]?\s*(\S+)",
    "likes": r"(?<!不)(?:讚數|按讚|讚|喜歡|喜欢|点赞|點讚|いいね|likes?)\s*[:：]?\s*(\S+)",
    "bookmarks": r"(?:書籤數|書籤|收藏|ブックマーク|bookmarks?)\s*[:：]?\s*(\S+)",
    "retweets": r"(?:轉推|轉發|轉貼|リポスト|リツイート|retweets?|reposts?|\bRT)\s*[:：]?\s*(\S+)",
}


def parse_metrics(line):
    out = {}
    t = norm(line)
    for key, pat in METRIC_PATTERNS.items():
        m = re.search(pat, t, re.I)
        if m:
            out[key] = parse_number(m.group(1))
    return out


def bullet_parts(line):
    """If line is a bullet, return (label_or_None, value, full_body)."""
    m = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$", line)
    if not m:
        return None
    body = m.group(1).strip()
    lm = re.match(r"^\**\s*([^`:：]{1,20}?)\s*\**\s*[:：]\s*(.*)$", body)
    if lm:
        return norm(lm.group(1)).replace("**", ""), lm.group(2).strip(), body
    return None, body, body


def empty_post():
    return {"rank": None, "author": None, "url": None, "post_id": None, "date": None,
            "datetime": None, "language": None, "is_article": False,
            "views": None, "likes": None, "bookmarks": None, "retweets": None,
            "point": None, "why_viral": None, "how_to_borrow": None, "note": None}


def set_url(post, text):
    um = URL_RE.search(text)
    if um and post["url"] is None:
        post["url"] = "https://x.com/%s/status/%s" % (um.group(1), um.group(2))
        post["post_id"] = um.group(2)
        if not post["author"]:
            post["author"] = um.group(1)
        return True
    return False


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
    lang = None
    for paren in re.findall(r"[（(]([^）)]*)[）)]", rest):
        lang = norm_language(paren)
        if lang:
            break
    if not lang:
        lang = norm_language(re.sub(r"@\w+", "", rest))
    post["language"] = lang
    if re.search(r"article|長文|长文", rest, re.I):
        post["is_article"] = True

    metrics_found = False
    last_field = None
    for ln in body:
        raw = ln.rstrip()
        if not raw.strip():
            last_field = None
            continue
        bp = bullet_parts(raw)
        if bp is None:
            if last_field and not raw.lstrip().startswith("#"):
                post[last_field] = ((post[last_field] or "") + " " + strip_md(raw.strip())).strip()
            continue
        label, value, full = bp
        last_field = None
        nfull = norm(full)
        is_field = label is not None and any(rx.match(label) for _, rx in FIELD_LABELS)

        if label in LINK_LABELS or (label is None and URL_RE.search(full) and post["url"] is None
                                    and not re.search(METRIC_WORDS, nfull)):
            if set_url(post, full):
                continue
            au = ANY_URL_RE.search(full)
            if au and post["url"] is None:
                post["url"] = au.group(0)
            continue
        if label is not None and re.match(r"^(發文|發文時間|發布|發布時間|發表|日期|時間|posted)", label, re.I):
            dm = DATE_RE.search(norm(value))
            if dm:
                post["date"] = "%04d-%02d-%02d" % (int(dm.group(1)), int(dm.group(2)), int(dm.group(3)))
                if dm.group(4) is not None:
                    post["datetime"] = "%s %02d:%s" % (post["date"], int(dm.group(4)), dm.group(5))
            continue
        if label is not None and re.match(r"^(語言|语言|lang)", label, re.I):
            post["language"] = norm_language(value) or post["language"]
            continue
        if label is not None and re.match(r"^(作者|帳號|账号)", label):
            am2 = re.search(r"@?([A-Za-z0-9_]{1,15})", value)
            if am2 and not post["author"]:
                post["author"] = am2.group(1)
            continue
        if not is_field and re.search(METRIC_WORDS, nfull, re.I) and \
                (label is None or re.match(r"^(數字|數據|互動|指標|metrics)", label, re.I)):
            got = parse_metrics(nfull)
            if got:
                for k, v in got.items():
                    post[k] = v
                metrics_found = True
                continue
        if is_field:
            for field, rx in FIELD_LABELS:
                if rx.match(label):
                    post[field] = strip_md(value) or None
                    last_field = field
                    break
            continue
        if post["url"] is None:
            set_url(post, full)

    if post["url"] is None:
        for ln in body:
            if set_url(post, ln):
                break
    if not metrics_found:
        for ln in body:
            if "曝光" in ln:
                for k, v in parse_metrics(ln).items():
                    post[k] = v
                break
    for f in ("rank", "author", "url", "point"):
        if post[f] is None:
            warnings.append("%s: 第 %s 則缺少 %s（標題：%s）" % (fname, post["rank"], f, heading))
    return post


def parse_table(lines):
    """Fallback: Markdown table with a rank column."""
    rows = [ln.strip() for ln in lines if ln.strip().startswith("|")]
    if len(rows) < 3:
        return []

    def cells(r):
        return [c.strip() for c in r.strip().strip("|").split("|")]

    header = [norm(strip_md(c)) for c in cells(rows[0])]

    def col(*names):
        for i, hc in enumerate(header):
            if any(n in hc for n in names):
                return i
        return None

    idx = {"rank": col("排名", "名次", "#"), "author": col("作者", "帳號"), "language": col("語言", "语言"),
           "date": col("日期", "發文"), "views": col("曝光", "瀏覽"), "likes": col("讚"),
           "bookmarks": col("書籤", "收藏"), "retweets": col("轉推", "轉發"), "point": col("重點"),
           "why_viral": col("為什麼", "會紅"), "how_to_borrow": col("借")}
    posts = []
    for r in rows[2:]:
        c = cells(r)

        def get(k):
            i = idx[k]
            return c[i] if i is not None and i < len(c) else None

        post = empty_post()
        post["rank"] = parse_number(get("rank"))
        post["language"] = norm_language(get("language"))
        for k in ("views", "likes", "bookmarks", "retweets"):
            post[k] = parse_number(get(k))
        for k in ("point", "why_viral", "how_to_borrow"):
            post[k] = strip_md(get(k) or "") or None
        set_url(post, r)
        am = re.search(r"@([A-Za-z0-9_]{1,15})", get("author") or r)
        if am:
            post["author"] = am.group(1)
        dm = DATE_RE.search(norm(get("date") or ""))
        if dm:
            post["date"] = "%04d-%02d-%02d" % (int(dm.group(1)), int(dm.group(2)), int(dm.group(3)))
        posts.append(post)
    return posts


def parse_file(path, warnings):
    with open(path, encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    fname = os.path.basename(path)
    lines = text.split("\n")
    sections = split_sections(lines)
    title = None
    for ln in lines:
        m = re.match(r"^#\s+(.*)$", ln)
        if m:
            title = m.group(1).strip()
            break
    start, end = period_from_file(path, text)
    summary = extract_summary(sections)
    if summary is None:
        warnings.append("%s: 找不到「總結」段落" % fname)

    posts = []
    top_bodies = [b for hd, b in sections if hd and re.search(r"top|前\s*\d+|排行|榜", hd, re.I)]
    for body in (top_bodies if top_bodies else [lines]):
        blocks = []
        cur = None
        for ln in body:
            m = re.match(r"^###(?!#)\s+(.*)$", ln)
            if m:
                cur = [m.group(1).strip(), []]
                blocks.append(cur)
            elif cur is not None:
                cur[1].append(ln)
        for heading, blines in blocks:
            if not re.match(r"^#?\s*\d+", norm(heading)) and "@" not in heading:
                continue
            posts.append(parse_post(heading, blines, warnings, fname))
    if not posts:
        posts = parse_table(lines)
        if posts:
            warnings.append("%s: 沒有 ### 貼文標題，改用表格解析" % fname)
    if not posts:
        warnings.append("%s: 找不到任何貼文" % fname)
    posts.sort(key=lambda p: (p["rank"] is None, p["rank"] or 0))
    return {
        "id": "%s_to_%s" % (start, end) if start and end else os.path.splitext(fname)[0],
        "file": "top10/" + fname,
        "title": title,
        "start": start,
        "end": end,
        "summary": summary,
        "posts": posts,
    }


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
    return 0


if __name__ == "__main__":
    sys.exit(main())
