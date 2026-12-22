// EWC DATA DEMO：前端搜尋、分類篩選與優惠狀態。只使用頁面上的公開資料，不讀取任何個人資料。
(function () {
  "use strict";
  var DAY = 86400000;
  var override = new URLSearchParams(location.search).get("today"); // 測試用：?today=2026-12-21
  var today = override ? new Date(override + "T00:00:00") : new Date(new Date().toDateString());
  var LABEL = { active: "進行中", ending: "即將到期", upcoming: "即將開始", expired: "已結束" };

  function statusOf(el) {
    var from = new Date(el.dataset.from + "T00:00:00"), to = new Date(el.dataset.to + "T00:00:00");
    if (today < from) return "upcoming";
    if (today > to) return "expired";
    if ((to - today) / DAY <= 30) return "ending";
    return "active";
  }
  function norm(s) { return (s || "").toLowerCase().replace(/台/g, "臺").replace(/\s+/g, ""); }

  document.querySelectorAll("[data-from][data-to]").forEach(function (el) {
    var st = statusOf(el); el.dataset.state = st;
    var badge = el.querySelector("[data-status]");
    if (badge) { badge.textContent = LABEL[st]; badge.className = "status " + st; }
  });

  var grid = document.getElementById("grid");
  if (!grid) return;
  var cards = Array.prototype.slice.call(grid.querySelectorAll(".card"));
  var q = document.getElementById("q"), city = document.getElementById("city"), type = document.getElementById("type");
  var sort = document.getElementById("sort"), hide = document.getElementById("hideExpired");
  var count = document.getElementById("count"), empty = document.getElementById("empty");
  var chips = document.querySelectorAll("[data-chip]");
  var params = new URLSearchParams(location.search), cat = params.get("cat") || "";
  q.value = params.get("q") || ""; city.value = params.get("city") || ""; type.value = params.get("type") || "";
  if (params.get("sort")) sort.value = params.get("sort");

  function apply() {
    var terms = norm(q.value) ? q.value.trim().split(/\s+/).map(norm) : [];
    var order = { featured: 0, ending: 1, active: 2, upcoming: 3, expired: 4 };
    var shown = 0;
    cards.sort(function (a, b) {
      if (sort.value === "name") return a.dataset.name.localeCompare(b.dataset.name, "zh-Hant");
      if (sort.value === "ending") {
        var ea = a.dataset.state === "expired" ? 1 : 0, eb = b.dataset.state === "expired" ? 1 : 0;
        return ea - eb || a.dataset.to.localeCompare(b.dataset.to) || a.dataset.id.localeCompare(b.dataset.id);
      }
      var sa = a.dataset.state === "expired" ? 1 : 0, sb = b.dataset.state === "expired" ? 1 : 0;
      return sa - sb || (b.dataset.featured - a.dataset.featured) || a.dataset.id.localeCompare(b.dataset.id);
    }).forEach(function (c) {
      var hay = norm(c.dataset.search);
      var ok = (!cat || c.dataset.cat === cat) && (!city.value || c.dataset.city === city.value) &&
        (!type.value || c.dataset.type === type.value) && !(hide.checked && c.dataset.state === "expired") &&
        terms.every(function (t) { return hay.indexOf(t) !== -1; });
      c.hidden = !ok; if (ok) shown++;
      grid.appendChild(c);
    });
    chips.forEach(function (b) { b.classList.toggle("active", b.dataset.chip === cat); });
    count.textContent = "共 " + shown + " 項優惠";
    empty.hidden = shown !== 0;
    var p = new URLSearchParams();
    if (q.value.trim()) p.set("q", q.value.trim()); if (cat) p.set("cat", cat);
    if (city.value) p.set("city", city.value); if (type.value) p.set("type", type.value);
    if (sort.value !== "featured") p.set("sort", sort.value); if (override) p.set("today", override);
    history.replaceState(null, "", location.pathname + (p.toString() ? "?" + p : ""));
  }
  chips.forEach(function (b) { b.addEventListener("click", function () { cat = b.dataset.chip; apply(); }); });
  [q].forEach(function (el) { el.addEventListener("input", apply); });
  [city, type, sort, hide].forEach(function (el) { el.addEventListener("change", apply); });
  apply();
})();
