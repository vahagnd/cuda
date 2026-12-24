// Keyboard shortcuts. Keys are ignored while typing in a form field or choosing in a <select>, and while a dialog
// is open.
// The video itself is controlled with YouTube's own player (and its own keys, once clicked).

function isFormField(target) {
  return (
    target instanceof HTMLInputElement ||
    target instanceof HTMLSelectElement ||
    target instanceof HTMLTextAreaElement ||
    target?.isContentEditable
  );
}

const SCROLL_KEYS = {
  ArrowUp: "lineUp",
  ArrowDown: "lineDown",
  PageUp: "pageUp",
  PageDown: "pageDown",
  Home: "start",
  End: "end",
};

/**
 * @param {{prevSection, nextSection, prevVideo, nextVideo, prevLesson, nextLesson, scroll, nextTab, toggleSync,
 *          toggleList, showHelp}} actions `scroll` gets the kind of scroll (see SCROLL_KEYS)
 */
export function initKeys(actions) {
  document.addEventListener("keydown", (event) => {
    // Ctrl and Cmd keys stay the browser's.
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
    if (isFormField(event.target) || document.querySelector("dialog[open]")) return;
    const scrollsCode = event.target.closest?.(".code-view") != null;

    let action = null;
    // ←/→ step through sections, Shift+←/→ through videos.
    if (event.key === "ArrowLeft") action = event.shiftKey ? actions.prevVideo : actions.prevSection;
    else if (event.key === "ArrowRight") action = event.shiftKey ? actions.nextVideo : actions.nextSection;
    // Shift+↑/↓ switch days; without Shift the arrows scroll the lesson, or the code once it is clicked.
    else if (event.key === "ArrowUp" && event.shiftKey) action = actions.prevLesson;
    else if (event.key === "ArrowDown" && event.shiftKey) action = actions.nextLesson;
    else if (event.key in SCROLL_KEYS && !scrollsCode) action = () => actions.scroll(SCROLL_KEYS[event.key]);
    // Space also presses a focused button.
    else if (event.key === " " && !scrollsCode && event.target.closest?.("button, a, summary") == null) {
      action = () => actions.scroll(event.shiftKey ? "pageUp" : "pageDown");
    } else if (event.key === "t" || event.key === "T") action = actions.nextTab;
    else if (event.key === "l" || event.key === "L") action = actions.toggleList;
    else if (event.key === "s" || event.key === "S") action = actions.toggleSync;
    else if (event.key === "?") action = actions.showHelp;
    if (action === null) return;

    // Stop the browser's own handling, e.g. the arrows scrolling the page or the list.
    event.preventDefault();
    action();
  });
}
