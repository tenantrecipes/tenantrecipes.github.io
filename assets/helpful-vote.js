(function () {
  "use strict";

  var root = document.querySelector("[data-hv]");
  if (!root) return;

  var yesBtn = root.querySelector('[data-hv-vote="up"]');
  var noBtn = root.querySelector('[data-hv-vote="down"]');
  var msgEl = root.querySelector("[data-hv-msg]");
  var followEl = root.querySelector("[data-hv-follow]");
  var chipEls = Array.prototype.slice.call(root.querySelectorAll("[data-hv-reason]"));
  if (!yesBtn || !noBtn || !msgEl) return;

  var endpoint = (root.getAttribute("data-feedback-endpoint") || "").trim().replace(/\/+$/, "");
  var path = (window.location.pathname || "/").replace(/\/index\.html$/, "/");
  var storageKey = "tr_hv_v1:" + path;
  var state = { vote: "", reason: "" };

  function loadState() {
    try {
      var raw = window.localStorage.getItem(storageKey);
      if (!raw) return;
      var parsed = JSON.parse(raw);
      if (parsed && (parsed.vote === "up" || parsed.vote === "down")) {
        state.vote = parsed.vote;
        state.reason = typeof parsed.reason === "string" ? parsed.reason : "";
      }
    } catch (_) {}
  }

  function saveState() {
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(state));
    } catch (_) {}
  }

  function render() {
    yesBtn.setAttribute("aria-pressed", state.vote === "up" ? "true" : "false");
    noBtn.setAttribute("aria-pressed", state.vote === "down" ? "true" : "false");

    if (followEl) {
      followEl.hidden = state.vote !== "down";
    }

    chipEls.forEach(function (chip) {
      var active = state.vote === "down" && chip.getAttribute("data-hv-reason") === state.reason;
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    });

    if (state.vote === "up") {
      msgEl.textContent = "Thanks for the feedback.";
      msgEl.classList.add("is-ok");
    } else if (state.vote === "down") {
      msgEl.textContent = state.reason ? "Thanks \u2014 noted." : "Thanks for the feedback.";
      msgEl.classList.add("is-ok");
    } else {
      msgEl.textContent = "";
      msgEl.classList.remove("is-ok");
    }
  }

  function sendVote() {
    if (!endpoint) return;
    var payload = { path: path, vote: state.vote, website: "" };
    if (state.vote === "down" && state.reason) {
      payload.reason = state.reason;
    }
    try {
      window.fetch(endpoint + "/api/feedback", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(payload),
        keepalive: true
      }).catch(function () {});
    } catch (_) {}
  }

  yesBtn.addEventListener("click", function () {
    state.vote = "up";
    state.reason = "";
    saveState();
    render();
    sendVote();
  });

  noBtn.addEventListener("click", function () {
    var prev = state.vote;
    state.vote = "down";
    if (prev !== "down") state.reason = "";
    saveState();
    render();
    sendVote();
  });

  chipEls.forEach(function (chip) {
    chip.addEventListener("click", function () {
      var reason = chip.getAttribute("data-hv-reason") || "";
      if (!reason) return;
      state.vote = "down";
      state.reason = reason;
      saveState();
      render();
      sendVote();
    });
  });

  loadState();
  render();
})();
