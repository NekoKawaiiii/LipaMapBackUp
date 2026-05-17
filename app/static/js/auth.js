/* ============================================================================
 * Client-side enhancements for the login/register forms.
 *
 * Responsibilities:
 *   1. Keep the submit button disabled until reCAPTCHA is solved
 *      (defence-in-depth; the server still re-verifies the token).
 *   2. Show a loading spinner while the request is in flight.
 *   3. Detect when Google's api.js fails to load (ad-blockers, offline,
 *      corporate proxies) and show a friendly fallback message.
 *
 * The `onRecaptchaSuccess`, `onRecaptchaExpired`, and `onRecaptchaError`
 * functions are referenced from the `data-callback` attributes on the
 * `g-recaptcha` div in the templates, so they must live on `window`.
 * ========================================================================== */

(function () {
  "use strict";

  var form = document.getElementById("auth-form");
  if (!form) return;

  var submitBtn = document.getElementById("submit-btn");
  var hint = document.getElementById("captcha-hint");
  var widget = form.querySelector(".g-recaptcha");

  function setHidden(el, hidden) {
    if (!el) return;
    if (hidden) el.setAttribute("hidden", "");
    else el.removeAttribute("hidden");
  }

  // ---- reCAPTCHA callbacks ------------------------------------------------
  // Google calls these from its iframe; expose on window.
  window.onRecaptchaSuccess = function () {
    if (submitBtn) submitBtn.disabled = false;
    setHidden(hint, true);
  };

  window.onRecaptchaExpired = function () {
    if (submitBtn) submitBtn.disabled = true;
    setHidden(hint, false);
  };

  window.onRecaptchaError = function () {
    // Network-level failure inside the widget itself.
    if (submitBtn) submitBtn.disabled = true;
    if (hint) {
      hint.textContent =
        "The verification service is currently unavailable. Please try again.";
      setHidden(hint, false);
    }
  };

  // ---- Submit handling ---------------------------------------------------
  form.addEventListener("submit", function (event) {
    // If the widget is present but no token is filled in, block submission
    // and surface the inline hint. This is purely a UX nicety: the server
    // performs the authoritative check.
    if (widget) {
      var token = (form.elements["g-recaptcha-response"] || {}).value || "";
      if (!token) {
        event.preventDefault();
        setHidden(hint, false);
        if (submitBtn) submitBtn.disabled = true;
        return;
      }
    }

    // Show the loading state. The form will navigate away on success, so we
    // don't need to clear it; on error the page reloads with a fresh button.
    if (submitBtn) {
      submitBtn.classList.add("is-loading");
      submitBtn.disabled = true;
    }
  });

  // ---- Fallback: detect when api.js failed to load ----------------------
  // After 6s, if `grecaptcha` never appeared on `window`, surface a friendly
  // message and let the user submit anyway. The backend will still reject
  // the request (fail-closed), but the user understands why.
  if (widget) {
    setTimeout(function () {
      if (typeof window.grecaptcha === "undefined") {
        if (hint) {
          hint.textContent =
            "Could not load the verification widget. Please check your " +
            "connection or disable ad-blockers and refresh.";
          setHidden(hint, false);
        }
        // Re-enable the button so the user isn't stuck — server will still
        // protect the endpoint.
        if (submitBtn) submitBtn.disabled = false;
      }
    }, 6000);
  }
})();
