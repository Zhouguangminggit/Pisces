document.documentElement.classList.add("js-ready");

/* ==========================================================================
   Message Dismiss
   ========================================================================== */
function dismissMessage(message) {
  if (!message || message.classList.contains("message--leaving")) return;
  message.classList.add("message--leaving");
  window.setTimeout(() => {
    const container = message.parentElement;
    message.remove();
    if (container && !container.querySelector("[data-message]")) container.remove();
  }, 220);
}

document.querySelectorAll("[data-message]").forEach((message) => {
  const closeButton = message.querySelector("[data-message-close]");
  closeButton?.addEventListener("click", () => dismissMessage(message));

  const timeout = Number.parseInt(message.dataset.autoDismiss || "", 10);
  if (Number.isFinite(timeout) && timeout > 0) {
    window.setTimeout(() => dismissMessage(message), timeout);
  }
});

/* ==========================================================================
   User Dropdown Menu
   ========================================================================== */
document.querySelectorAll("[data-user-menu]").forEach((menu) => {
  const button = menu.querySelector("[data-user-menu-button]");
  const dropdown = menu.querySelector("[data-user-menu-dropdown]");
  if (!button || !dropdown) return;

  const close = () => {
    dropdown.hidden = true;
    button.setAttribute("aria-expanded", "false");
  };
  const open = () => {
    dropdown.hidden = false;
    button.setAttribute("aria-expanded", "true");
    dropdown.querySelector("a, button")?.focus();
  };
  button.addEventListener("click", () => {
    if (dropdown.hidden) open();
    else close();
  });
  menu.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      close();
      button.focus();
    }
  });
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target)) close();
  });
});

/* ==========================================================================
   Category Tree Accordion
   ========================================================================== */
document.querySelectorAll(".category-tree__item").forEach((item) => {
  const parent = item.querySelector(".category-tree__parent");
  if (!parent) return;
  const children = item.querySelector(".category-tree__children");
  if (!children) return;

  parent.addEventListener("click", (event) => {
    event.preventDefault();
    item.classList.toggle("category-tree__item--open");
  });
});

/* ==========================================================================
   Banner Carousel
   ========================================================================== */
document.querySelectorAll("[data-carousel]").forEach((carousel) => {
  const slides = carousel.querySelectorAll("[data-carousel-slide]");
  const dots = carousel.querySelectorAll("[data-carousel-dot]");
  const prevBtn = carousel.querySelector("[data-carousel-prev]");
  const nextBtn = carousel.querySelector("[data-carousel-next]");
  if (!slides.length) return;

  let current = 0;
  let interval = null;
  const delay = 5000;

  const show = (index) => {
    slides.forEach((s, i) => {
      s.classList.toggle("is-active", i === index);
    });
    dots.forEach((d, i) => {
      d.classList.toggle("is-active", i === index);
      d.setAttribute("aria-current", i === index ? "true" : "false");
    });
    current = index;
  };

  const next = () => show((current + 1) % slides.length);
  const prev = () => show((current - 1 + slides.length) % slides.length);
  const start = () => { interval = setInterval(next, delay); };
  const stop = () => { clearInterval(interval); };

  show(0);
  start();

  carousel.addEventListener("mouseenter", stop);
  carousel.addEventListener("mouseleave", start);

  prevBtn?.addEventListener("click", () => { stop(); prev(); start(); });
  nextBtn?.addEventListener("click", () => { stop(); next(); start(); });

  dots.forEach((dot, i) => {
    dot.addEventListener("click", () => { stop(); show(i); start(); });
  });
});
