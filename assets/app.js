(function () {
  "use strict";

  var DEFAULTS = { q: "", period: "all", lang: "", author: "", sort: "rank" };
  var SORTS = ["rank", "views", "likes", "bookmarks", "retweets", "date"];
  var LANG_ORDER = ["簡中", "英文", "日文", "繁中"];
  var periods = [];
  var allPosts = [];

  var $ = function (id) { return document.getElementById(id); };
  var els = {
    form: $("controls"), q: $("q"), period: $("period"), lang: $("lang"), author: $("author"),
    sort: $("sort"), count: $("count"), reset: $("reset"), copy: $("copy"),
    summaries: $("summaries"), cards: $("cards"), empty: $("empty"), error: $("load-error"),
    tpl: $("card-tpl")
  };

  function fmtNum(n) {
    if (n === null || n === undefined) return null;
    return Number(n).toLocaleString("en-US");
  }

  function shortRange(p) {
    if (!p.start || !p.end) return p.id;
    var s = p.start.replace(/-/g, "/");
    var e = p.end.slice(0, 4) === p.start.slice(0, 4) ? p.end.slice(5).replace(/-/g, "/") : p.end.replace(/-/g, "/");
    return s + " – " + e;
  }

  function readState() {
    var sp = new URLSearchParams(location.search);
    var st = {};
    Object.keys(DEFAULTS).forEach(function (k) { st[k] = sp.has(k) ? sp.get(k) : DEFAULTS[k]; });
    if (SORTS.indexOf(st.sort) === -1) st.sort = DEFAULTS.sort;
    return st;
  }

  function writeState(st, replace) {
    var sp = new URLSearchParams();
    Object.keys(DEFAULTS).forEach(function (k) {
      if (st[k] !== DEFAULTS[k] && st[k] !== "") sp.set(k, st[k]);
    });
    var qs = sp.toString();
    var url = location.pathname + (qs ? "?" + qs : "") + location.hash;
    try {
      if (replace) history.replaceState(null, "", url); else history.pushState(null, "", url);
    } catch (e) { /* file:// 等環境不支援時略過 */ }
  }

  function fillSelect(sel, values, allLabel, labelFn) {
    var current = sel.value;
    while (sel.options.length > 1) sel.remove(1);
    sel.options[0].textContent = allLabel;
    values.forEach(function (v) {
      var o = document.createElement("option");
      o.value = v;
      o.textContent = labelFn ? labelFn(v) : v;
      sel.appendChild(o);
    });
    sel.value = current;
  }

  function setupOptions() {
    var newestFirst = periods.slice().reverse();
    while (els.period.options.length > 1) els.period.remove(1);
    newestFirst.forEach(function (p) {
      var o = document.createElement("option");
      o.value = p.id;
      o.textContent = shortRange(p) + "（" + p.posts.length + " 則）";
      els.period.appendChild(o);
    });
    var langs = {};
    var authors = {};
    allPosts.forEach(function (x) {
      if (x.language) langs[x.language] = true;
      if (x.author) authors[x.author.toLowerCase()] = x.author;
    });
    var langList = Object.keys(langs).sort(function (a, b) {
      var ia = LANG_ORDER.indexOf(a), ib = LANG_ORDER.indexOf(b);
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.localeCompare(b);
    });
    fillSelect(els.lang, langList, "全部語言");
    fillSelect(els.author, Object.keys(authors).sort().map(function (k) { return authors[k]; }), "全部作者", function (a) { return "@" + a; });
  }

  function applyStateToControls(st) {
    els.q.value = st.q;
    els.period.value = st.period;
    if (els.period.value !== st.period) { st.period = "all"; els.period.value = "all"; }
    els.lang.value = st.lang;
    if (els.lang.value !== st.lang) { st.lang = ""; }
    els.author.value = st.author;
    if (els.author.value !== st.author) {
      // 作者大小寫不同也接受
      var found = Array.prototype.find.call(els.author.options, function (o) { return o.value.toLowerCase() === st.author.toLowerCase(); });
      if (found) { els.author.value = found.value; st.author = found.value; } else { st.author = ""; }
    }
    els.sort.value = st.sort;
  }

  function controlsToState() {
    return { q: els.q.value.trim(), period: els.period.value || "all", lang: els.lang.value, author: els.author.value, sort: els.sort.value };
  }

  function matches(x, st, terms) {
    if (st.period !== "all" && x._period.id !== st.period) return false;
    if (st.lang && x.language !== st.lang) return false;
    if (st.author && (x.author || "").toLowerCase() !== st.author.toLowerCase()) return false;
    if (terms.length) {
      var hay = [x.author ? "@" + x.author : "", x.point, x.why_viral, x.how_to_borrow, x.note, x.language]
        .filter(Boolean).join(" ").toLowerCase();
      for (var i = 0; i < terms.length; i++) if (hay.indexOf(terms[i]) === -1) return false;
    }
    return true;
  }

  function cmpNullableDesc(a, b, key) {
    var va = a[key], vb = b[key];
    if (va === null || va === undefined) return (vb === null || vb === undefined) ? 0 : 1;
    if (vb === null || vb === undefined) return -1;
    return vb - va;
  }

  function byPeriodThenRank(a, b) {
    var pa = a._period.start || "", pb = b._period.start || "";
    if (pa !== pb) return pa < pb ? 1 : -1;
    return (a.rank || 999) - (b.rank || 999);
  }

  function sortPosts(list, sort) {
    var arr = list.slice();
    if (sort === "rank") arr.sort(byPeriodThenRank);
    else if (sort === "date") arr.sort(function (a, b) {
      var da = a.datetime || a.date || "", db = b.datetime || b.date || "";
      if (!da) return db ? 1 : 0;
      if (!db) return -1;
      return da < db ? 1 : da > db ? -1 : byPeriodThenRank(a, b);
    });
    else arr.sort(function (a, b) { return cmpNullableDesc(a, b, sort) || byPeriodThenRank(a, b); });
    return arr;
  }

  function renderSummaries(st) {
    els.summaries.textContent = "";
    var shown = periods.filter(function (p) { return st.period === "all" || p.id === st.period; }).slice().reverse();
    function block(p) {
      var d = document.createElement("div");
      d.className = "summary";
      var h = document.createElement("h2");
      h.textContent = shortRange(p) + " 本期總結";
      d.appendChild(h);
      var text = p.summary || "這一期沒有總結。";
      text.split("\n").forEach(function (line) {
        var para = document.createElement("p");
        para.textContent = line;
        d.appendChild(para);
      });
      return d;
    }
    if (!shown.length) return;
    els.summaries.appendChild(block(shown[0]));
    if (shown.length > 1) {
      var more = document.createElement("details");
      more.className = "summary-more";
      var s = document.createElement("summary");
      s.textContent = "看其他 " + (shown.length - 1) + " 期的總結";
      more.appendChild(s);
      shown.slice(1).forEach(function (p) { more.appendChild(block(p)); });
      els.summaries.appendChild(more);
    }
  }

  function metric(dl, label, value) {
    var d = document.createElement("div");
    var dt = document.createElement("dt");
    dt.textContent = label;
    var dd = document.createElement("dd");
    var f = fmtNum(value);
    if (f === null) { dd.textContent = "—"; dd.className = "na"; dd.title = "沒有取得數字"; }
    else dd.textContent = f;
    d.appendChild(dt); d.appendChild(dd);
    dl.appendChild(d);
  }

  function renderCard(x, showPeriod) {
    var node = els.tpl.content.firstElementChild.cloneNode(true);
    node.querySelector(".rank").textContent = x.rank !== null && x.rank !== undefined ? String(x.rank) : "–";
    node.querySelector(".rank").setAttribute("aria-label", "第 " + x.rank + " 名");
    var author = node.querySelector(".author");
    author.textContent = x.author ? "@" + x.author : "（作者不明）";
    if (x.url) author.href = x.url; else author.removeAttribute("target");
    var meta = [];
    if (x.language) meta.push(x.language);
    if (x.is_article) meta.push("X Article 長文");
    if (x.datetime || x.date) meta.push("發文 " + (x.datetime || x.date).replace(/-/g, "/"));
    node.querySelector(".meta").textContent = meta.join(" · ");
    var tag = node.querySelector(".period-tag");
    if (showPeriod) tag.textContent = shortRange(x._period); else tag.remove();
    var point = node.querySelector(".point");
    if (x.point) point.textContent = x.point; else { point.textContent = "（沒有重點摘要）"; point.classList.add("is-missing"); }
    var dl = node.querySelector(".metrics");
    metric(dl, "曝光", x.views);
    metric(dl, "讚", x.likes);
    metric(dl, "書籤", x.bookmarks);
    metric(dl, "轉推", x.retweets);
    function detail(cls, text) {
      var det = node.querySelector("details." + cls);
      if (text) { det.querySelector("p").textContent = text; det.hidden = false; } else det.remove();
    }
    detail("why", x.why_viral);
    detail("borrow", x.how_to_borrow);
    detail("note", x.note);
    var open = node.querySelector(".open");
    if (x.url) open.href = x.url; else open.remove();
    return node;
  }

  function render(st) {
    var terms = st.q.toLowerCase().split(/\s+/).filter(Boolean);
    var list = sortPosts(allPosts.filter(function (x) { return matches(x, st, terms); }), st.sort);
    els.cards.textContent = "";
    var frag = document.createDocumentFragment();
    list.forEach(function (x) { frag.appendChild(renderCard(x, st.period === "all" && periods.length > 1)); });
    els.cards.appendChild(frag);
    els.empty.hidden = list.length !== 0;
    var scope = allPosts.filter(function (x) { return st.period === "all" || x._period.id === st.period; }).length;
    els.count.textContent = "顯示 " + list.length + " / " + scope + " 則";
    renderSummaries(st);
  }

  function update(replace) {
    var st = controlsToState();
    writeState(st, replace);
    render(st);
  }

  function init() {
    fetch("data/top10.json", { cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (data) {
        periods = Array.isArray(data) ? data : [];
        periods.forEach(function (p) {
          (p.posts || []).forEach(function (x) { x._period = p; allPosts.push(x); });
        });
        setupOptions();
        var st = readState();
        applyStateToControls(st);
        render(st);

        var t = null;
        els.q.addEventListener("input", function () {
          clearTimeout(t);
          t = setTimeout(function () { update(true); }, 150);
        });
        [els.period, els.lang, els.author, els.sort].forEach(function (el) {
          el.addEventListener("change", function () { update(false); });
        });
        els.form.addEventListener("submit", function (e) { e.preventDefault(); update(true); });
        els.reset.addEventListener("click", function () {
          els.q.value = ""; els.period.value = "all"; els.lang.value = ""; els.author.value = ""; els.sort.value = "rank";
          update(false);
        });
        els.copy.addEventListener("click", function () {
          var url = location.href;
          var done = function () { els.copy.textContent = "已複製"; setTimeout(function () { els.copy.textContent = "複製篩選連結"; }, 1600); };
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(url).then(done, function () { window.prompt("複製這個連結", url); });
          } else window.prompt("複製這個連結", url);
        });
        window.addEventListener("popstate", function () {
          var st2 = readState();
          applyStateToControls(st2);
          render(st2);
        });
      })
      .catch(function (err) {
        console.error("載入 data/top10.json 失敗", err);
        els.error.hidden = false;
      });
  }

  init();
})();
