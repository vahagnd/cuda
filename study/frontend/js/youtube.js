// YouTube videos: an embedded YouTube player (IFrame Player API) with resume, watched marks, a remembered speed
// and "play next". YouTube draws its own controls, captions, settings and full screen.
// The API script is loaded from youtube.com the first time a YouTube video is opened, never before.

import { WATCHED_RATIO, getSpeed, getVideoState, markWatched, savePosition, saveSpeed } from "./progress.js";

const API_URL = "https://www.youtube.com/iframe_api";
const POLL_MS = 1000;
const SAVE_EVERY_MS = 5000;
// Resume only past the first seconds and not at the very end.
const RESUME_MIN_SECONDS = 3;
const RESUME_END_MARGIN_SECONDS = 5;
// YT.PlayerState values.
const ENDED = 0;
const PLAYING = 1;
const PAUSED = 2;

let apiPromise = null;

/** Load the IFrame Player API once; resolves with window.YT. */
function loadApi() {
  if (apiPromise === null) {
    apiPromise = new Promise((resolve, reject) => {
      if (window.YT?.Player) {
        resolve(window.YT);
        return;
      }
      const previous = window.onYouTubeIframeAPIReady;
      window.onYouTubeIframeAPIReady = () => {
        previous?.();
        resolve(window.YT);
      };
      const script = document.createElement("script");
      script.src = API_URL;
      script.onerror = () => {
        apiPromise = null;
        reject(new Error("Could not load the YouTube player"));
      };
      document.head.append(script);
    });
  }
  return apiPromise;
}

export class YouTubePlayer {
  /**
   * @param {{box: HTMLElement, onEnded: () => void, onWatched: () => void,
   *          onError: (message: string) => void}} parts
   */
  constructor({ box, onEnded, onWatched, onError }) {
    Object.assign(this, { box, onEnded, onWatched, onError });
    this.player = null;
    this.ready = null;
    this.slug = null;
    this.number = null;
    this.watchedMarked = false;
    this.lastSave = 0;
    this.pollTimer = null;
    // Increases on every open/close, so a slow API load for an older video is dropped.
    this.token = 0;
    window.addEventListener("pagehide", () => this.saveNow());
  }

  get active() {
    return this.slug !== null;
  }

  /** Open a YouTube video of a lesson, paused at its resume position; `video` is {number, youtube_id, ...}. */
  async open(slug, video) {
    this.saveNow();
    const token = ++this.token;
    this.slug = slug;
    this.number = video.number;
    const state = getVideoState(slug, video.number);
    this.watchedMarked = state.w;
    this.lastSave = Date.now();
    const start =
      state.t > RESUME_MIN_SECONDS && !(state.d > 0 && state.t >= state.d - RESUME_END_MARGIN_SECONDS)
        ? Math.floor(state.t)
        : 0;
    this.box.hidden = false;

    // The first video is built into the new player; later ones are cued into it. Neither plays by itself, so
    // changing videos never auto-plays.
    const first = this.ready === null;
    let player;
    try {
      player = await this.getPlayer({ videoId: video.youtube_id, start });
    } catch (error) {
      console.error(error);
      if (token === this.token) this.onError("Could not load the YouTube player. Are you online?");
      return;
    }
    if (token !== this.token) return;
    if (!first) player.cueVideoById({ videoId: video.youtube_id, startSeconds: start });
    this.applyPreferences();
  }

  /** Stop and hide the player, for a lesson without videos. */
  close() {
    this.saveNow();
    this.token++;
    this.slug = null;
    this.number = null;
    this.stopPolling();
    this.player?.stopVideo?.();
    this.box.hidden = true;
  }

  /** The shared player, created on first use with `initial` ({videoId, start}) loaded. */
  getPlayer(initial = null) {
    if (this.ready === null) {
      this.ready = loadApi().then(
        (YT) =>
          new Promise((resolve) => {
            const host = document.createElement("div");
            this.box.replaceChildren(host);
            const player = new YT.Player(host, {
              width: "100%",
              height: "100%",
              videoId: initial?.videoId,
              playerVars: { rel: 0, playsinline: 1, origin: location.origin, start: initial?.start || undefined },
              events: {
                onReady: () => {
                  this.player = player;
                  resolve(player);
                },
                onStateChange: (event) => this.onStateChange(event.data),
                onPlaybackRateChange: (event) => saveSpeed(event.data),
                onError: (event) => this.onError(`YouTube can't play this video (error ${event.data})`),
              },
            });
          }),
      );
      this.ready.catch(() => (this.ready = null));
    }
    return this.ready;
  }

  applyPreferences() {
    this.player?.setPlaybackRate(getSpeed());
  }

  onStateChange(state) {
    if (!this.active) return;
    if (state === PLAYING) {
      // The speed can only be set once the video is loaded; YouTube picks the nearest rate it supports.
      if (this.player.getPlaybackRate() !== getSpeed()) this.player.setPlaybackRate(getSpeed());
      this.startPolling();
    } else {
      this.stopPolling();
    }
    if (state === PAUSED) this.saveNow();
    if (state === ENDED) {
      this.markAsWatched();
      this.onEnded();
    }
  }

  startPolling() {
    this.stopPolling();
    this.pollTimer = setInterval(() => this.onTimeUpdate(), POLL_MS);
  }

  stopPolling() {
    clearInterval(this.pollTimer);
    this.pollTimer = null;
  }

  onTimeUpdate() {
    const current = this.player?.getCurrentTime?.() ?? 0;
    const duration = this.player?.getDuration?.() ?? 0;
    if (!this.watchedMarked && duration > 0 && current / duration >= WATCHED_RATIO) this.markAsWatched();
    if (Date.now() - this.lastSave >= SAVE_EVERY_MS) this.saveNow();
  }

  markAsWatched() {
    if (!this.active) return;
    this.saveNow();
    if (this.watchedMarked) return;
    this.watchedMarked = true;
    markWatched(this.slug, this.number);
    this.onWatched();
  }

  /** Keep in step when the current video's watched mark is changed by hand (the ✓ button in the video bar). */
  setWatchedMark(number, watched) {
    if (number === this.number) this.watchedMarked = watched;
  }

  saveNow() {
    if (!this.active || this.player === null) return;
    const duration = this.player.getDuration?.() ?? 0;
    // A cued video reports 0 until it starts; skip, or it would overwrite the saved position.
    if (!(duration > 0)) return;
    const current = this.player.getCurrentTime?.() ?? 0;
    const state = this.player.getPlayerState?.();
    if (current === 0 && state !== PLAYING) return;
    this.lastSave = Date.now();
    savePosition(this.slug, this.number, current, duration);
  }

  /** Play the current video, e.g. the next one after a video ended. */
  play() {
    if (this.active) this.getPlayer().then((player) => player.playVideo());
  }
}
