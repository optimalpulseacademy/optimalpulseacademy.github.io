/* Free Udemy courses: reads /udemy/courses.json and fills the top bar, the course cards
   and any link marked data-udemy-link="<key>". A course counts as free only while its
   status is "free" AND the coupon end date has not passed. Otherwise the referral link is used.
   Text is set with textContent only. No trackers, no third-party calls. */
(function () {
  function isFree(c, now) {
    var end = Date.parse(c.coupon_end);
    return c.status === "free" && !isNaN(end) && now < end;
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function render(data) {
    var now = (window.OPA_NOW ? Date.parse(window.OPA_NOW) : Date.now());
    var courses = (data && data.courses) || [];
    var anyFree = false;
    var byKey = {};
    courses.forEach(function (c) {
      c._free = isFree(c, now);
      c._url = c._free ? c.coupon_url : c.referral_url;
      if (c._free) anyFree = true;
      byKey[c.key] = c;
    });

    var bar = document.getElementById("udemy-bar");
    if (bar) {
      var freeKeys = courses.filter(function (c) { return c._free; }).map(function (c) { return c.key; });
      var t = bar.querySelector(".ud-bar-t");
      if (t) {
        var names = { billing: "medical billing", credentialing: "credentialing" };
        if (freeKeys.length === 1) t.textContent = "Free for a limited time: our " + (names[freeKeys[0]] || freeKeys[0]) + " course on Udemy. ";
        else t.textContent = "Free for a limited time: our medical billing and credentialing courses on Udemy. ";
      }
      bar.hidden = freeKeys.length === 0;
    }

    var grid = document.getElementById("udemy-cards");
    var sec = document.getElementById("free-courses");
    if (grid && sec) {
      grid.textContent = "";
      courses.forEach(function (c) {
        var card = el("div", "ud-card");
        card.setAttribute("data-course", c.key);
        card.setAttribute("data-state", c._free ? "free" : "referral");
        card.appendChild(el("h3", "ud-t", c.title));
        card.appendChild(el("p", "ud-s", c.summary));
        if (c._free) card.appendChild(el("p", "ud-f", "Free with coupon until " + c.coupon_end_label));
        var a = el("a", "ud-btn", c._free ? "Get it free on Udemy" : "View course on Udemy");
        a.href = c._url;
        a.target = "_blank";
        a.rel = "noopener";
        card.appendChild(a);
        grid.appendChild(card);
      });
      var h = document.getElementById("udemy-h");
      if (h) h.textContent = anyFree ? "Free for a limited time on Udemy" : "Our short courses on Udemy";
      sec.hidden = courses.length === 0;
    }

    document.querySelectorAll("[data-udemy-link]").forEach(function (a) {
      var c = byKey[a.getAttribute("data-udemy-link")];
      if (c && c._url) { a.href = c._url; a.target = "_blank"; a.rel = "noopener"; }
    });
  }
  window.OPA_renderUdemy = render;
  try {
    fetch("/udemy/courses.json", { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (d) render(d); })
      .catch(function () {});
  } catch (e) {}
})();
