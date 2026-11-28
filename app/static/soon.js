// A friendly "coming soon" card for features that aren't ready on this site yet. Every page loads this file.
// Use: comingSoon("Pro is coming soon", "We're still building payments...")
(() => {
  let card = null;
  let timer = null;

  function build() {
    card = document.createElement("div");
    card.className = "soon";
    card.setAttribute("role", "status");
    card.setAttribute("aria-live", "polite");
    card.hidden = true;
    card.innerHTML =
      '<span class="soon-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z"/></svg></span>' +
      '<div class="soon-body"><span class="soon-tag">In the works</span><b class="soon-title"></b><span class="soon-text"></span></div>' +
      '<button type="button" class="soon-close" aria-label="Close">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>';
    card.querySelector(".soon-close").addEventListener("click", hide);
    // Stays while the pointer is on it, so there's time to read.
    card.addEventListener("mouseenter", () => clearTimeout(timer));
    card.addEventListener("mouseleave", later);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !card.hidden) hide(); });
    document.body.append(card);
  }

  function later() {
    clearTimeout(timer);
    timer = setTimeout(hide, 6000);
  }

  function hide() {
    clearTimeout(timer);
    card.classList.remove("show");
    setTimeout(() => { if (!card.classList.contains("show")) card.hidden = true; }, 200);
  }

  window.comingSoon = (title, text) => {
    if (!card) build();
    card.querySelector(".soon-title").textContent = title;
    card.querySelector(".soon-text").textContent = text;
    card.hidden = false;
    card.classList.remove("show");
    void card.offsetWidth; // Restarts the entrance animation when it's already showing.
    card.classList.add("show");
    later();
  };
})();
