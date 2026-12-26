// Without JavaScript the three links stay visible on narrow screens.
(() => {
  const header = document.querySelector(".head");
  const menu = header.querySelector(".menu");
  const links = header.querySelector("#primary");
  function toggle(open) {
    links.classList.toggle("open", open);
    menu.setAttribute("aria-expanded", String(open));
  }

  menu.addEventListener("click", () => {
    const open = !links.classList.contains("open");
    toggle(open);
    if (open) links.querySelector("a").focus();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && links.classList.contains("open")) {
      toggle(false);
      menu.focus();
    }
  });
  document.addEventListener("click", event => {
    if (!header.contains(event.target)) toggle(false);
  });
  header.addEventListener("focusout", event => {
    if (event.relatedTarget && !header.contains(event.relatedTarget)) toggle(false);
  });
  header.classList.add("collapsible");
})();
