// An in-app confirm dialog in the app's own style, instead of the browser's confirm() box.
// confirmDialog({title, message, confirmLabel, danger}) resolves to true (confirmed) or false (cancelled, Esc,
// click on the backdrop). Cancel has the focus, so Enter alone never confirms a destructive action.

function el(tag, className = "", text = "") {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

/** Ask for confirmation; resolves to true only when the confirm button is pressed. */
export function confirmDialog({ title, message, confirmLabel = "OK", cancelLabel = "Cancel", danger = false }) {
  return new Promise((resolve) => {
    const dialog = el("dialog", "confirm-dialog");
    dialog.setAttribute("aria-labelledby", "confirm-title");
    const heading = el("h2", "", title);
    heading.id = "confirm-title";
    const text = el("p", "confirm-message", message);

    const actions = el("form", "confirm-actions");
    actions.method = "dialog";
    const cancel = el("button", "icon-button", cancelLabel);
    cancel.value = "cancel";
    const ok = el("button", `icon-button ${danger ? "danger" : "primary"}`, confirmLabel);
    ok.value = "ok";
    actions.append(cancel, ok);
    dialog.append(heading, text, actions);

    // A click on the backdrop (outside the dialog box) cancels.
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close("cancel");
    });
    dialog.addEventListener("close", () => {
      resolve(dialog.returnValue === "ok");
      dialog.remove();
    });
    document.body.append(dialog);
    dialog.showModal();
    cancel.focus();
  });
}
