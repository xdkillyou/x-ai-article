(function () {
  "use strict";

  var DEFAULTS = { q: "", period: "all", lang: "", author: "", cat: "" };
  var CATS = ["", "A", "B"];
  var LANG_ORDER = ["簡中", "英文", "日文", "繁中"];
  var periods = [];
  var allPosts = [];

  var $ = function (id) { return document.getElementById(id); };
  var els = {
    form: $("controls"), q: $("q"), period: $("period"), lang: $("lang"), author: $("author"),
    cat: $("cat"), count: $("count"), reset: $("reset"), copy: $("copy"),
    summaries: $("summaries"), cards: $("cards"), empty: $("empty"), error: $("load-error"),
    tpl: $("card-tpl")
  };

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
    if (CATS.indexOf(st.cat) === -1) st.cat = DEFAULTS.cat;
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
    els.cat.value = st.cat;
  }

  function controlsToState() {
    return { q: els.q.value.trim(), period: els.period.value || "all", lang: els.lang.value, author: els.author.value, cat: els.cat.value };
  }

  function matches(x, st, terms) {
    if (st.period !== "all" && x._period.id !== st.period) return false;
    if (st.lang && x.language !== st.lang) return false;
    if (st.cat && x.category !== st.cat) return false;
    if (st.author && (x.author || "").toLowerCase() !== st.author.toLowerCase()) return false;
    if (terms.length) {
      var hay = [x.author ? "@" + x.author : "", x.summary, x.why, (x.learn || []).join(" "), x.limit, x.language, x.subcategory_name]
        .filter(Boolean).join(" ").toLowerCase();
      for (var i = 0; i < terms.length; i++) if (hay.indexOf(terms[i]) === -1) return false;
    }
    return true;
  }

  function byPeriodThenRank(a, b) {
    var pa = a._period.start || "", pb = b._period.start || "";
    if (pa !== pb) return pa < pb ? 1 : -1;
    return (a.rank || 999) - (b.rank || 999);
  }

  function sortPosts(list) {
    return list.slice().sort(byPeriodThenRank);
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

  function renderCard(x, showPeriod) {
    var node = els.tpl.content.firstElementChild.cloneNode(true);
    node.querySelector(".rank").textContent = x.rank !== null && x.rank !== undefined ? String(x.rank) : "–";
    node.querySelector(".rank").setAttribute("aria-label", "第 " + x.rank + " 篇");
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
    var cat = node.querySelector(".cat-tag");
    if (x.subcategory) {
      cat.textContent = x.subcategory + "｜" + (x.subcategory_name || "");
      cat.classList.add("cat-" + x.category);
    } else node.querySelector(".tags").remove();
    function fill(cls, text, fallback) {
      var el = node.querySelector(cls);
      if (text) el.textContent = text; else { el.textContent = fallback; el.classList.add("is-missing"); }
    }
    fill(".summary-text", x.summary, "（沒有簡單總結）");
    fill(".why-text", x.why, "（沒有入選原因）");
    var chips = node.querySelector(".chips");
    (x.criteria || []).forEach(function (c) {
      var li = document.createElement("li");
      li.textContent = c.code + " " + c.name;
      chips.appendChild(li);
    });
    if (!chips.children.length) chips.remove();
    var learn = node.querySelector(".learn-list");
    if (x.learn && x.learn.length) {
      x.learn.forEach(function (t) { var li = document.createElement("li"); li.textContent = t; learn.appendChild(li); });
    } else {
      var li0 = document.createElement("li"); li0.textContent = "（沒有整理）"; li0.className = "is-missing"; learn.appendChild(li0);
    }
    var limit = node.querySelector(".limit");
    if (x.limit) { limit.textContent = "內容限制：" + x.limit; limit.hidden = false; } else limit.remove();
    var open = node.querySelector(".open");
    if (x.url) open.href = x.url; else open.remove();
    return node;
  }

  function render(st) {
    var terms = st.q.toLowerCase().split(/\s+/).filter(Boolean);
    var list = sortPosts(allPosts.filter(function (x) { return matches(x, st, terms); }));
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
        [els.period, els.lang, els.author, els.cat].forEach(function (el) {
          el.addEventListener("change", function () { update(false); });
        });
        els.form.addEventListener("submit", function (e) { e.preventDefault(); update(true); });
        els.reset.addEventListener("click", function () {
          els.q.value = ""; els.period.value = "all"; els.lang.value = ""; els.author.value = ""; els.cat.value = "";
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
