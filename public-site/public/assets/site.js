/* Shared page behavior: phone line display and lead forms. No dependencies. */
(function () {
  "use strict";
  var cfg = window.BBG || { email: "theboydsbusinessgroup@gmail.com", businesses: {} };
  var EMAIL = cfg.email || "theboydsbusinessgroup@gmail.com";
  var brand = document.documentElement.getAttribute("data-brand") || "group";
  var biz = (cfg.businesses && cfg.businesses[brand]) || {};

  function initPhone() {
    var els = document.querySelectorAll("[data-phone]");
    var on = !!(biz.phone && biz.phoneDisplay);
    Array.prototype.forEach.call(els, function (el) {
      if (on) {
        el.textContent = biz.phoneDisplay;
        if (el.tagName === "A") el.setAttribute("href", "tel:" + biz.phone);
      } else {
        el.textContent = "Phone line opening soon";
        el.removeAttribute("href");
      }
    });
    if (!on) {
      Array.prototype.forEach.call(document.querySelectorAll("[data-phone-note]"), function (n) {
        n.hidden = true;
      });
    }
  }

  function setStatus(form, state, text) {
    var s = form.querySelector(".form__status");
    if (!s) return;
    s.setAttribute("data-state", state);
    s.textContent = text;
  }

  var ERR = "We couldn't send that. Please email " + "theboydsbusinessgroup@gmail.com";
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function initForm(form) {
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var f = form.elements;
      function val(n) { return f[n] && typeof f[n].value === "string" ? f[n].value.trim() : ""; }
      if (val("company_url")) return; // honeypot: ignore silently
      var email = val("email");
      if (!EMAIL_RE.test(email) || email.length > 254) {
        setStatus(form, "error", "Please enter a valid email address.");
        if (f.email && f.email.focus) f.email.focus();
        return;
      }
      var payload = {
        business: form.getAttribute("data-lead") || brand,
        name: val("name"),
        email: email,
        phone: val("phone"),
        company: val("business"),
        message: val("message"),
        company_url: ""
      };
      var btn = form.querySelector('[type="submit"]');
      if (btn) btn.disabled = true;
      setStatus(form, "pending", "Sending...");
      fetch("/api/lead", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }).then(function (r) {
        if (r.status === 200) {
          setStatus(form, "ok", "Thanks. We got your request and will reply by email.");
          form.reset();
        } else {
          setStatus(form, "error", ERR);
        }
      }).catch(function () {
        setStatus(form, "error", ERR);
      }).then(function () {
        if (btn) btn.disabled = false;
      });
    });
  }

  function init() {
    initPhone();
    Array.prototype.forEach.call(document.querySelectorAll("form[data-lead]"), initForm);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
