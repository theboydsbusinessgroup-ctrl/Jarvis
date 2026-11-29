/* AI support chat widget. No dependencies. All message text via textContent. */
(function () {
  "use strict";
  var cfg = window.BBG || { email: "theboydsbusinessgroup@gmail.com", businesses: {} };
  var brand = document.documentElement.getAttribute("data-brand") || "group";
  var biz = (cfg.businesses && cfg.businesses[brand]) || { name: "Our", faq: [] };
  var faq = biz.faq || [];
  var NO_ANSWER = "I don't have that answer. Email theboydsbusinessgroup@gmail.com and a person will reply.";
  var history = [];
  var busy = false;
  var lastOpener = null;

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  var launcher = el("button", "bbg-chat__launcher", "Chat");
  launcher.type = "button";
  launcher.setAttribute("aria-haspopup", "dialog");
  launcher.setAttribute("aria-label", "Open chat with the " + biz.name + " assistant");

  var panel = el("div", "bbg-chat__panel");
  panel.hidden = true;
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-labelledby", "bbg-chat-title");

  var head = el("div", "bbg-chat__head");
  var headText = el("div");
  var title = el("h2", "bbg-chat__title", biz.name + " assistant");
  title.id = "bbg-chat-title";
  var note = el("p", "bbg-chat__note", "AI assistant. It can make mistakes; for anything important, email us.");
  headText.appendChild(title);
  headText.appendChild(note);
  var closeBtn = el("button", "bbg-chat__close", "Close");
  closeBtn.type = "button";
  closeBtn.setAttribute("aria-label", "Close chat");
  head.appendChild(headText);
  head.appendChild(closeBtn);

  var log = el("div", "bbg-chat__log");
  log.setAttribute("role", "log");
  log.setAttribute("aria-live", "polite");
  var chips = el("div", "bbg-chat__chips");
  var form = el("form", "bbg-chat__form");
  form.setAttribute("autocomplete", "off");
  var input = el("input", "bbg-chat__input");
  input.type = "text";
  input.maxLength = 1000;
  input.setAttribute("aria-label", "Your message");
  input.placeholder = "Type your question";
  var send = el("button", "bbg-chat__send", "Send");
  send.type = "submit";
  form.appendChild(input);
  form.appendChild(send);

  panel.appendChild(head);
  panel.appendChild(log);
  panel.appendChild(chips);
  panel.appendChild(form);

  function addMsg(role, text) {
    var m = el("div", "bbg-chat__msg bbg-chat__msg--" + (role === "user" ? "user" : "bot"), text);
    log.appendChild(m);
    log.scrollTop = log.scrollHeight;
    return m;
  }

  faq.forEach(function (item) {
    var c = el("button", "bbg-chat__chip", item.q);
    c.type = "button";
    c.addEventListener("click", function () { ask(item.q); });
    chips.appendChild(c);
  });

  function tokens(s) {
    var stop = { the:1, a:1, an:1, is:1, are:1, do:1, does:1, i:1, you:1, we:1, it:1, to:1, of:1, and:1, or:1, for:1, what:1, how:1, can:1, my:1, me:1, in:1, on:1, this:1, that:1, your:1, get:1 };
    return (String(s).toLowerCase().match(/[a-z0-9$]+/g) || []).filter(function (w) { return w.length > 1 && !stop[w]; });
  }
  function localAnswer(q) {
    var qt = tokens(q);
    var best = null, bestScore = 0;
    faq.forEach(function (item) {
      var set = {};
      tokens(item.q + " " + item.a).forEach(function (w) { set[w] = 1; });
      var qset = {};
      tokens(item.q).forEach(function (w) { qset[w] = 1; });
      var score = 0;
      qt.forEach(function (w) { if (set[w]) score += qset[w] ? 2 : 1; });
      if (score > bestScore) { bestScore = score; best = item; }
    });
    return bestScore >= 2 ? best.a : NO_ANSWER;
  }

  function ask(text) {
    text = String(text || "").trim();
    if (!text || busy) return;
    busy = true;
    send.disabled = true;
    addMsg("user", text);
    history.push({ role: "user", content: text });
    var pending = addMsg("bot", "...");
    var done = function (reply) {
      pending.textContent = reply;
      history.push({ role: "assistant", content: reply });
      busy = false;
      send.disabled = false;
      log.scrollTop = log.scrollHeight;
    };
    var fallback = function () { done(localAnswer(text)); };
    var msgs = history.slice(-12);
    // History ends with the new user turn; the first sent turn must be a user turn.
    while (msgs.length && msgs[0].role !== "user") msgs.shift();
    msgs = msgs.map(function (m) { return { role: m.role, content: String(m.content).slice(0, 1500) }; });
    fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ business: brand, messages: msgs })
    }).then(function (r) {
      if (!r.ok && r.status !== 429) throw new Error("http " + r.status);
      return r.json();
    }).then(function (j) {
      if (j && typeof j.reply === "string" && j.reply && !j.fallback) done(j.reply);
      else fallback();
    }).catch(fallback);
  }

  function open(opener) {
    lastOpener = opener || document.activeElement;
    panel.hidden = false;
    launcher.hidden = true;
    if (!log.children.length) {
      addMsg("bot", "Hi, I'm the " + biz.name + " AI assistant. Ask a question or pick one below.");
    }
    input.focus();
  }
  function close() {
    panel.hidden = true;
    launcher.hidden = false;
    var back = lastOpener && document.contains(lastOpener) && lastOpener.offsetParent !== null ? lastOpener : launcher;
    back.focus();
  }

  launcher.addEventListener("click", function () { open(launcher); });
  closeBtn.addEventListener("click", close);
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var t = input.value;
    input.value = "";
    ask(t);
  });
  panel.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { e.preventDefault(); close(); return; }
    if (e.key === "Tab") { // keep focus inside the dialog
      var f = panel.querySelectorAll("button, input");
      var list = Array.prototype.filter.call(f, function (n) { return !n.disabled; });
      if (!list.length) return;
      var first = list[0], last = list[list.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });

  function init() {
    document.body.appendChild(launcher);
    document.body.appendChild(panel);
    Array.prototype.forEach.call(document.querySelectorAll("[data-open-chat]"), function (b) {
      b.addEventListener("click", function () { open(b); });
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
