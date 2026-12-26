// Linked figures still open the original image if scripting is disabled.
(() => {
  if (!window.HTMLDialogElement) return;
  const dialog = document.createElement("dialog");
  dialog.className = "lightbox";
  dialog.setAttribute("aria-label", "Enlarged research figure");
  const close = document.createElement("button");
  close.type = "button";
  close.textContent = "Close ×";
  const figure = document.createElement("img");
  dialog.append(close, figure);
  document.body.append(dialog);

  function open(trigger) {
    const image = trigger.matches("img") ? trigger : trigger.closest("figure").querySelector("img");
    figure.src = trigger.href || image.dataset.full || image.src;
    figure.alt = image.alt;
    dialog.showModal();
  }

  document.querySelectorAll("img[data-zoomable]").forEach(image => {
    image.setAttribute("role", "button");
    image.setAttribute("aria-haspopup", "dialog");
    image.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        open(image);
      }
    });
  });
  document.addEventListener("click", event => {
    const trigger = event.target.closest("[data-enlarge], img[data-zoomable]");
    if (!trigger || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    open(trigger);
  });
  close.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => figure.removeAttribute("src"));
})();
