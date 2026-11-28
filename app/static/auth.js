"use strict";

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const mode = { "/signup": "signup", "/forgot": "forgot", "/reset": "reset" }[location.pathname] || "signin";

const MODES = {
  signin: {
    title: "Sign in", lede: "Welcome back. Pick up your job search where you left off.", submit: "Sign in",
    google: true, switchText: "New to Offerline? ", switchLink: ["/signup", "Create a free account"],
  },
  signup: {
    title: "Create your account", lede: "Free to start. No card needed.", submit: "Create account",
    google: true, switchText: "Already have an account? ", switchLink: ["/signin", "Sign in"],
  },
  forgot: {
    title: "Reset your password", lede: "Enter the email you signed up with and we'll send you a link to choose a new password.",
    submit: "Send reset link", google: false, switchText: "Remembered it? ", switchLink: ["/signin", "Back to sign in"],
  },
  reset: {
    title: "Choose a new password", lede: "You'll be signed in right after.", submit: "Save new password",
    google: false, switchText: "", switchLink: ["/signin", "Back to sign in"],
  },
};

const GOOGLE_ERRORS = {
  google_not_set_up: "Sign in with Google isn't set up on this site yet. Use your email and password for now.",
  google_cancelled: "Google sign-in was cancelled. Try again, or use your email and password.",
  google_failed: "Google sign-in didn't work. Please try again.",
  google_unverified: "Your Google account's email isn't verified, so we can't use it to sign in.",
};

function showError(message) {
  $("auth-error").textContent = message;
  $("auth-error").hidden = !message;
}

function showInfo(message) {
  $("auth-info").textContent = message;
  $("auth-info").hidden = !message;
}

function setup() {
  const m = MODES[mode];
  document.title = `${m.title} · Offerline`;
  $("auth-title").textContent = m.title;
  $("auth-lede").textContent = m.lede;
  $("auth-submit").textContent = m.submit;
  $("google-block").hidden = !m.google;
  $("google-label").textContent = mode === "signup" ? "Sign up with Google" : "Continue with Google";
  $("pw-label").textContent = mode === "reset" ? "New password" : "Password";
  $("a-password").autocomplete = mode === "signin" ? "current-password" : "new-password";
  for (const el of document.querySelectorAll("[data-modes]")) el.hidden = !el.dataset.modes.split(" ").includes(mode);

  const link = document.createElement("a");
  link.href = m.switchLink[0];
  link.textContent = m.switchLink[1];
  $("auth-switch").replaceChildren(m.switchText, link);

  if (params.get("error")) showError(GOOGLE_ERRORS[params.get("error")] || GOOGLE_ERRORS.google_failed);
  if (mode === "reset" && !params.get("token")) showError("This reset link is incomplete. Open the link from your email again, or ask for a new one.");

  const first = mode === "signup" ? $("a-name") : mode === "reset" ? $("a-password") : $("a-email");
  first.focus();
  loadSite();
}

// What works on this site. Until we know, everything is treated as working.
let site = { google: true, email: true };
async function loadSite() {
  try {
    site = await (await fetch("/api/auth/providers")).json();
  } catch {
    // Keep the defaults.
  }
}

const SOON = {
  google: ["Google sign-in is coming soon", "We're still setting it up. For now, use your email and a password. It only takes a minute."],
  reset: ["Password reset is coming soon", "We can't send reset emails yet. If you're locked out, you can create a new account for now."],
};

$("google-btn").addEventListener("click", (e) => {
  if (site.google) return;
  e.preventDefault();
  comingSoon(...SOON.google);
});

document.querySelector('a[href="/forgot"]').addEventListener("click", (e) => {
  if (site.email) return;
  e.preventDefault();
  comingSoon(...SOON.reset);
});

$("pw-toggle").addEventListener("click", () => {
  const input = $("a-password");
  const show = input.type === "password";
  input.type = show ? "text" : "password";
  $("pw-toggle").textContent = show ? "Hide" : "Show";
  $("pw-toggle").setAttribute("aria-label", show ? "Hide password" : "Show password");
});

$("auth-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  showError("");
  showInfo("");
  const name = $("a-name").value.trim();
  const email = $("a-email").value.trim();
  const password = $("a-password").value;

  if (mode === "signup" && !name) return showError("Enter your name.");
  if (mode !== "reset" && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return showError("Enter a valid email address, like name@example.com.");
  if (mode !== "forgot" && !password) return showError("Enter your password.");
  if ((mode === "signup" || mode === "reset") && password.length < 8) return showError("Use a password with at least 8 characters.");
  if ((mode === "forgot" || mode === "reset") && !site.email) return comingSoon(...SOON.reset);

  const routes = {
    signin: ["/api/auth/signin", { email, password }],
    signup: ["/api/auth/signup", { name, email, password }],
    forgot: ["/api/auth/forgot", { email }],
    reset: ["/api/auth/reset", { token: params.get("token") || "", password }],
  };
  const [path, body] = routes[mode];
  const button = $("auth-submit");
  const label = button.textContent;
  button.disabled = true;
  button.textContent = "Please wait…";
  try {
    const response = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = Array.isArray(data.detail) ? "Please check the form and try again." : data.detail;
      throw new Error(detail || "Something went wrong. Please try again.");
    }
    if (mode === "forgot") {
      showInfo(`If ${email} has an Offerline account, a reset link is on its way. It works for 60 minutes. Check your spam folder too.`);
      $("auth-form").reset();
    } else {
      location.href = "/";
      return;
    }
  } catch (err) {
    showError(err.message === "Failed to fetch" ? "Offerline isn't responding. Check your connection and try again." : err.message);
  }
  button.disabled = false;
  button.textContent = label;
});

setup();
