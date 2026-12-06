/* Progres belajar disimpan di browser (localStorage), tanpa mengubah database. */
(function () {
  var KEY = "catbkd.progress.v1";
  function load() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function save(d) { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) {} }
  function doneSet(mid) { var d = load(); return d[mid] || []; }
  function mark(mid, slug) {
    var d = load(); d[mid] = d[mid] || [];
    if (d[mid].indexOf(slug) < 0) d[mid].push(slug);
    save(d);
  }
  function count(mid, slugs) {
    var s = doneSet(mid), n = 0;
    slugs.forEach(function (x) { if (s.indexOf(x) >= 0) n++; });
    return n;
  }
  function slugsOf(el) { return (el.getAttribute("data-slugs") || "").split(",").filter(Boolean); }
  function render() {
    document.querySelectorAll("[data-slugs]").forEach(function (el) {
      var mid = el.getAttribute("data-mid"); if (!mid) return;
      var sl = slugsOf(el), n = count(mid, sl), t = sl.length, p = t ? Math.round(n * 100 / t) : 0;
      if (el.classList.contains("bl-count")) { el.textContent = n + "/" + t; return; }
      var bar = el.querySelector(".bl-bar i"); if (bar) { bar.style.width = p + "%"; bar.style.borderRightWidth = p ? "3px" : "0"; }
      var pct = el.querySelector(".bl-pct"); if (pct) pct.textContent = n + "/" + t + " lesson · " + p + "%";
    });
    document.querySelectorAll(".bl-sub").forEach(function (a) {
      var mid = a.getAttribute("data-mid"), slug = a.getAttribute("data-slug");
      if (doneSet(mid).indexOf(slug) >= 0) a.classList.add("is-done");
    });
    var start = document.getElementById("bl-start");
    if (start) {
      var mid2 = start.getAttribute("data-mid"), sl2 = slugsOf(start), d = doneSet(mid2);
      var next = sl2.filter(function (x) { return d.indexOf(x) < 0; })[0];
      if (next && d.length) { start.textContent = "Lanjut baca →"; start.href = "/belajar/" + mid2 + "/" + next; }
    }
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest(".bl-done");
    if (a && a.getAttribute("data-mark") === "1") mark(a.getAttribute("data-mid"), a.getAttribute("data-slug"));
  });
  var sheet = document.getElementById("bl-sheet");
  function openS() { if (sheet) { sheet.hidden = false; document.body.classList.add("bl-lock"); var c = sheet.querySelector(".is-cur"); if (c) c.scrollIntoView({block: "center"}); } }
  function closeS() { if (sheet) { sheet.hidden = true; document.body.classList.remove("bl-lock"); } }
  var o = document.getElementById("bl-open"), c = document.getElementById("bl-close");
  if (o) o.addEventListener("click", openS);
  if (c) c.addEventListener("click", closeS);
  if (sheet) sheet.addEventListener("click", function (e) { if (e.target === sheet) closeS(); });
  render();
})();
