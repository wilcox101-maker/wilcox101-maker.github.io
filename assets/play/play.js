/* Shared shell for /arcade/ and /workshop/: header, footer, skin switcher, best-score storage.
   Each page has <body data-page="/arcade/..."> and empty <header id="top"> / <footer id="foot"> slots. */
(function () {
  var SKINS = [["workbench", "Bench"], ["phosphor", "Phosphor"], ["amber", "Amber"]];
  var KEY = "bt-skin";
  var root = document.documentElement;
  function get() { try { return localStorage.getItem(KEY) || ""; } catch (e) { return ""; } }
  var q = new URLSearchParams(location.search).get("skin");
  var skin = q || get() || root.getAttribute("data-skin") || "workbench";
  if (!SKINS.some(function (s) { return s[0] === skin; })) skin = "workbench";
  root.setAttribute("data-skin", skin);

  var NAV = [["Projects", "/"], ["Start here", "/start/"], ["Dock", "/dock/"], ["Downloads", "/downloads/"], ["Log", "/log/"],
    ["Bench", "/bench/"], ["Resources", "/resources/"], ["Arcade", "/arcade/"], ["Workshop", "/workshop/"], ["Contact", "/contact/"]];

  function build() {
    var page = document.body.getAttribute("data-page") || location.pathname;
    var top = document.getElementById("top");
    if (top) {
      var nav = NAV.map(function (n) {
        var cur = n[1] !== "/" && page.indexOf(n[1]) === 0;
        return '<a href="' + n[1] + '"' + (cur ? ' aria-current="page"' : "") + ">" + n[0] + "</a>";
      }).join("");
      var sk = SKINS.map(function (s) {
        return '<button type="button" data-skin="' + s[0] + '" aria-pressed="' + (s[0] === skin) + '">' + s[1] + "</button>";
      }).join("");
      top.className = "top";
      top.innerHTML = '<div class="wrap"><a class="brand" href="/">wilcox101-maker</a><nav class="nav" aria-label="Site">' +
        nav + '</nav><div class="skins" role="group" aria-label="Look">Look ' + sk + "</div></div>";
      top.querySelectorAll(".skins button").forEach(function (b) {
        b.addEventListener("click", function () {
          skin = b.getAttribute("data-skin");
          root.setAttribute("data-skin", skin);
          try { localStorage.setItem(KEY, skin); } catch (e) {}
          top.querySelectorAll(".skins button").forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
          document.dispatchEvent(new CustomEvent("skin", { detail: skin }));
        });
      });
    }
    var foot = document.getElementById("foot");
    if (foot) {
      foot.className = "foot";
      foot.innerHTML = '<div class="wrap"><div class="links"><a href="/arcade/">Arcade</a><a href="/workshop/">Workshop</a>' +
        '<a href="https://github.com/wilcox101-maker/wilcox101-maker.github.io">Source</a>' +
        '<a href="/assets/play/CREDITS.md">Credits</a></div><p>Original games and tools, free and open source. Everything runs in your ' +
        "browser: nothing you type, draw or upload leaves your device. Fonts are SIL OFL 1.1.</p></div>";
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build); else build();

  /* Theme colours for canvas code, read live from CSS variables. */
  window.BT = {
    css: function (name) { return getComputedStyle(root).getPropertyValue(name).trim(); },
    best: function (game, score, lowerIsBetter) {
      var k = "bt-best-" + game, old = null;
      try { old = JSON.parse(localStorage.getItem(k)); } catch (e) {}
      if (score == null) return old;
      var better = old == null || (lowerIsBetter ? score < old : score > old);
      if (better) { try { localStorage.setItem(k, JSON.stringify(score)); } catch (e) {} return score; }
      return old;
    },
    reduced: matchMedia("(prefers-reduced-motion: reduce)").matches
  };
})();
