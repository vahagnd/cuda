// Draggable dividers: between the left panel and the document, and between the video and the list under it.

import { getSplit, getVideoHeight, saveSplit, saveVideoHeight } from "./progress.js";

/**
 * Make `divider` draggable with the primary button. While dragging, `divider` has `.dragging` and the body
 * `bodyClass` (which turns off pointer events on the video and the document, see app.css).
 *
 * The drag always ends, however it ends: on `pointerup` or `pointercancel`, when the pointer capture is lost
 * (released outside the window, another app takes focus, a context menu opens), on a move with no button
 * pressed, or when the window loses focus. Otherwise the body class could stay and leave the page unclickable.
 */
function makeDraggable(divider, bodyClass, { onStart, onMove, onEnd }) {
  let pointerId = null;

  const finish = () => {
    if (pointerId === null) return;
    const id = pointerId;
    pointerId = null;
    if (divider.hasPointerCapture(id)) divider.releasePointerCapture(id);
    divider.classList.remove("dragging");
    document.body.classList.remove(bodyClass);
    onEnd();
  };

  divider.addEventListener("pointerdown", (event) => {
    if (event.button !== 0) return;
    finish();
    event.preventDefault();
    pointerId = event.pointerId;
    divider.setPointerCapture(pointerId);
    divider.classList.add("dragging");
    document.body.classList.add(bodyClass);
    onStart(event);
  });

  divider.addEventListener("pointermove", (event) => {
    if (event.pointerId !== pointerId) return;
    if (event.buttons === 0) finish();
    else onMove(event);
  });

  const endOn = (event) => {
    if (event.pointerId === pointerId) finish();
  };
  divider.addEventListener("pointerup", endOn);
  divider.addEventListener("pointercancel", endOn);
  divider.addEventListener("lostpointercapture", endOn);
  window.addEventListener("pointerup", endOn, true);
  window.addEventListener("blur", finish);
}

// ---------- Panels split ----------

const MIN_PERCENT = 20;
const MAX_PERCENT = 80;
const DEFAULT_PERCENT = 50;

const clamp = (value) => Math.min(MAX_PERCENT, Math.max(MIN_PERCENT, value));

export function initLayout(workspace, divider) {
  const apply = (percent) => workspace.style.setProperty("--split", `${percent}%`);
  let percent = clamp(Number(getSplit()) || DEFAULT_PERCENT);
  apply(percent);

  makeDraggable(divider, "resizing", {
    onStart: () => {},
    onMove: (event) => {
      const rect = workspace.getBoundingClientRect();
      percent = clamp(((event.clientX - rect.left) / rect.width) * 100);
      apply(percent);
    },
    onEnd: () => saveSplit(Math.round(percent * 10) / 10),
  });

  divider.addEventListener("dblclick", () => {
    percent = DEFAULT_PERCENT;
    apply(percent);
    saveSplit(percent);
  });
}

// ---------- Video height ----------

const MIN_VIDEO_PX = 120;
// Room the list under the video keeps when the video is made as tall as possible.
const MIN_LIST_PX = 80;

/** Drag `divider` up or down to set the video's height; double-click to go back to 16:9 from the width. */
export function initVideoResize(frame, divider, list) {
  const apply = (dvh) => {
    frame.classList.toggle("sized", dvh !== null);
    if (dvh === null) frame.style.removeProperty("--video-height");
    else frame.style.setProperty("--video-height", `${dvh}dvh`);
  };
  const saved = Number(getVideoHeight());
  apply(saved > 0 ? saved : null);

  let start = null;
  makeDraggable(divider, "row-resizing", {
    onStart: (event) => {
      const height = frame.querySelector(".video-stage").getBoundingClientRect().height;
      start = { y: event.clientY, height, max: height + list.getBoundingClientRect().height - MIN_LIST_PX };
    },
    onMove: (event) => {
      const px = Math.min(start.max, Math.max(MIN_VIDEO_PX, start.height + event.clientY - start.y));
      apply(Math.round((px / window.innerHeight) * 1000) / 10);
    },
    onEnd: () => {
      const value = frame.style.getPropertyValue("--video-height");
      saveVideoHeight(value ? Number.parseFloat(value) : null);
      start = null;
    },
  });

  divider.addEventListener("dblclick", () => {
    apply(null);
    saveVideoHeight(null);
  });
}
