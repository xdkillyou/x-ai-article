(function () {
  "use strict";

  var DEFAULTS = { q: "", period: "all", org: "", type: "", author: "", lang: "" };
  var TYPES = ["", "建議", "研究"];
  var LANG_ORDER = ["簡中", "英文", "日文", "繁中"];
  var periods = [];
  var accounts = [];
  var allPosts = [];

  var $ = function (id) { return document.getElementById(id); };
  var els = {
    form: $("controls"), q: $("q"), period: $("period"), org: $("org"), type: $("type"), author: $("author"), lang: $("lang"),
    count: $("count"), reset: $("reset"), copy: $("copy"),
    summaries: $("summaries"), cards: $("cards"), empty: $("empty"), error: $("load-error"), tpl: $("card-tpl"),
    accountsCount: $("accounts-count"), accountsList: $("accounts-list")
  };

  function shortRange(p) {
    if (!p.start || !p.end) return p.id;
    var s = p.start.replace(/-/g, "/");
    var e = p.end.slice(0, 4) === p.start.slice(0, 4) ? p.end.slice(5).replace(/-/g, "/") : p.end.replace(/-/g, "/");
    return s + " – " + e + (p.note ? "（" + p.note + "）" : "");
  }

  function readState() {
    var sp = new URLSearchParams(location.search);
    var st = {};
    Object.keys(DEFAULTS).forEach(function (k) { st[k] = sp.has(k) ? sp.get(k) : DEFAULTS[k]; });
    if (TYPES.indexOf(st.type) === -1) st.type = DEFAULTS.type;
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

  function uniq(list) {
    var seen = {}, out = [];
    list.forEach(function (v) { if (v && !seen[v]) { seen[v] = true; out.push(v); } });
    return out;
  }

  function setupOptions() {
    var newestFirst = periods.slice().reverse();
    while (els.period.options.length > 1) els.period.remove(1);
    newestFirst.forEach(function (p) {
      var o = document.createElement("option");
      o.value = p.id;
      o.textContent = shortRange(p) + "（" + p.posts.length + " 篇）";
      els.period.appendChild(o);
    });
    var orgOrder = uniq(accounts.map(function (a) { return a.org; }));
    var orgs = uniq(allPosts.map(function (x) { return x.org; })).sort(function (a, b) {
      var ia = orgOrder.indexOf(a), ib = orgOrder.indexOf(b);
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
    });
    fillSelect(els.org, orgs, "全部單位");
    var authors = {};
    allPosts.forEach(function (x) { if (x.handle) authors[x.handle.toLowerCase()] = x; });
    fillSelect(els.author, Object.keys(authors).sort().map(function (k) { return authors[k].handle; }), "全部作者", function (h) {
      var x = authors[h.toLowerCase()];
      return "@" + h + (x && x.name ? "（" + x.name + "）" : "");
    });
    var langs = uniq(allPosts.map(function (x) { return x.language; })).sort(function (a, b) {
      var ia = LANG_ORDER.indexOf(a), ib = LANG_ORDER.indexOf(b);
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.localeCompare(b);
    });
    fillSelect(els.lang, langs, "全部語言");
  }

  function renderAccounts() {
    els.accountsCount.textContent = String(accounts.length);
    els.accountsList.textContent = "";
    var byOrg = {};
    accounts.forEach(function (a) { (byOrg[a.org] = byOrg[a.org] || []).push(a); });
    Object.keys(byOrg).forEach(function (org) {
      var box = document.createElement("div");
      box.className = "accounts-org";
      var h = document.createElement("h2");
      h.textContent = org;
      box.appendChild(h);
      var ul = document.createElement("ul");
      byOrg[org].forEach(function (a) {
        var li = document.createElement("li");
        var link = document.createElement("a");
        link.href = "https://x.com/" + a.handle;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "@" + a.handle;
        li.appendChild(link);
        li.appendChild(document.createTextNode(" " + a.name));
        ul.appendChild(li);
      });
      box.appendChild(ul);
      els.accountsList.appendChild(box);
    });
  }

  function fixSelect(sel, value) {
    sel.value = value;
    if (sel.value !== value) {
      var found = Array.prototype.find.call(sel.options, function (o) { return o.value.toLowerCase() === String(value).toLowerCase(); });
      if (found) sel.value = found.value; else sel.value = "";
    }
    return sel.value;
  }

  function applyStateToControls(st) {
    els.q.value = st.q;
    st.period = fixSelect(els.period, st.period) || "all";
    st.org = fixSelect(els.org, st.org);
    st.type = fixSelect(els.type, st.type);
    st.author = fixSelect(els.author, st.author);
    st.lang = fixSelect(els.lang, st.lang);
  }

  function controlsToState() {
    return { q: els.q.value.trim(), period: els.period.value || "all", org: els.org.value, type: els.type.value, author: els.author.value, lang: els.lang.value };
  }

  function matches(x, st, terms) {
    if (st.period !== "all" && x._period.id !== st.period) return false;
    if (st.org && x.org !== st.org) return false;
    if (st.type && x.type !== st.type) return false;
    if (st.lang && x.language !== st.lang) return false;
    if (st.author && (x.handle || "").toLowerCase() !== st.author.toLowerCase()) return false;
    if (terms.length) {
      var hay = [x.handle ? "@" + x.handle : "", x.name, x.org, x.summary, x.why, (x.learn || []).join(" "), x.limit, x.language, x.type, x.form]
        .filter(Boolean).join(" ").toLowerCase();
      for (var i = 0; i < terms.length; i++) if (hay.indexOf(terms[i]) === -1) return false;
    }
    return true;
  }

  function sortPosts(list) {
    return list.slice().sort(function (a, b) {
      var pa = a._period.start || "", pb = b._period.start || "";
      if (pa !== pb) return pa < pb ? 1 : -1;
      var da = a.datetime || "", db = b.datetime || "";
      return da < db ? -1 : da > db ? 1 : 0;
    });
  }

  function renderSummaries(st) {
    els.summaries.textContent = "";
    var shown = periods.filter(function (p) { return st.period === "all" || p.id === st.period; }).slice().reverse();
    function block(p) {
      var d = document.createElement("div");
      d.className = "summary";
      var h = document.createElement("h2");
      h.textContent = shortRange(p) + " 本期說明";
      d.appendChild(h);
      var text = p.posts.length ? (p.summary || "") : "本期沒有符合的貼文。";
      (text || "這一期沒有說明。").split("\n").forEach(function (line) {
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
      s.textContent = "看其他 " + (shown.length - 1) + " 期的說明";
      more.appendChild(s);
      shown.slice(1).forEach(function (p) { more.appendChild(block(p)); });
      els.summaries.appendChild(more);
    }
  }

  function renderCard(x, showPeriod) {
    var node = els.tpl.content.firstElementChild.cloneNode(true);
    var author = node.querySelector(".author");
    author.textContent = x.handle ? "@" + x.handle : "（作者不明）";
    if (x.url) author.href = x.url; else author.removeAttribute("target");
    node.querySelector(".author-name").textContent = x.name || "";
    var meta = [];
    if (x.language) meta.push(x.language);
    if (x.form) meta.push(x.form);
    if (x.datetime) meta.push("發文 " + x.datetime.replace(/-/g, "/"));
    node.querySelector(".meta").textContent = meta.join(" · ");
    var tag = node.querySelector(".period-tag");
    if (showPeriod) tag.textContent = shortRange(x._period); else tag.remove();
    var tt = node.querySelector(".type-tag");
    if (x.type) { tt.textContent = x.type; tt.classList.add(x.type === "研究" ? "type-research" : "type-advice"); }
    var ot = node.querySelector(".org-tag");
    if (x.org) ot.textContent = x.org; else ot.remove();
    function fill(cls, text, fallback) {
      var el = node.querySelector(cls);
      if (text) el.textContent = text; else { el.textContent = fallback; el.classList.add("is-missing"); }
    }
    fill(".summary-text", x.summary, "（沒有簡單總結）");
    fill(".why-text", x.why, "（沒有記錄原因）");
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
    els.count.textContent = "顯示 " + list.length + " / " + scope + " 篇";
    renderSummaries(st);
  }

  function update(replace) {
    var st = controlsToState();
    writeState(st, replace);
    render(st);
  }

  function init() {
    fetch("data/researchers.json", { cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (data) {
        periods = data && Array.isArray(data.periods) ? data.periods : [];
        accounts = data && Array.isArray(data.accounts) ? data.accounts : [];
        periods.forEach(function (p) {
          (p.posts || []).forEach(function (x) { x._period = p; allPosts.push(x); });
        });
        setupOptions();
        renderAccounts();
        var st = readState();
        applyStateToControls(st);
        render(st);

        var t = null;
        els.q.addEventListener("input", function () {
          clearTimeout(t);
          t = setTimeout(function () { update(true); }, 150);
        });
        [els.period, els.org, els.type, els.author, els.lang].forEach(function (el) {
          el.addEventListener("change", function () { update(false); });
        });
        els.form.addEventListener("submit", function (e) { e.preventDefault(); update(true); });
        els.reset.addEventListener("click", function () {
          els.q.value = ""; els.period.value = "all"; els.org.value = ""; els.type.value = ""; els.author.value = ""; els.lang.value = "";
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
        console.error("載入 data/researchers.json 失敗", err);
        els.error.hidden = false;
      });
  }

  init();
})();
