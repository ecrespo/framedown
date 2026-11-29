// framedown HTML player: play/pause and a scrubber over window.__fd.seek (REQ-EXP-002).
// This script is only added to exported players; the render runtime (fd.js) stays clock-free.
(function () {
  "use strict";
  var fd = window.__fd;
  var stage = document.querySelector(".fd-stage");
  var button = document.querySelector("[data-fd-play]");
  var scrub = document.querySelector("input[data-fd-scrub]");
  var label = document.querySelector("[data-fd-time]");
  var playing = false;
  var origin = 0;
  var offset = 0;

  function fit() {
    var scale = Math.min(window.innerWidth / fd.width, (window.innerHeight - 56) / fd.height);
    stage.style.transform = "scale(" + scale + ")";
    document.querySelector(".fd-player-frame").style.height = fd.height * scale + "px";
    document.querySelector(".fd-player-frame").style.width = fd.width * scale + "px";
  }

  function show(t) {
    scrub.value = String(t);
    label.textContent = t.toFixed(1) + " / " + fd.duration.toFixed(1) + " s";
    return fd.seek(t);
  }

  function tick(now) {
    if (!playing) return;
    var t = offset + (now - origin) / 1000;
    if (t >= fd.duration) {
      t = fd.duration;
      playing = false;
      button.textContent = "Play";
    }
    show(t);
    if (playing) window.requestAnimationFrame(tick);
  }

  button.addEventListener("click", function () {
    playing = !playing;
    button.textContent = playing ? "Pause" : "Play";
    if (playing) {
      offset = Number(scrub.value) >= fd.duration ? 0 : Number(scrub.value);
      origin = performance.now();
      window.requestAnimationFrame(tick);
    }
  });

  scrub.addEventListener("input", function () {
    var t = Number(scrub.value);
    offset = t;
    origin = performance.now();
    show(t);
  });

  scrub.max = String(fd.duration);
  scrub.step = String(1 / fd.fps);
  window.addEventListener("resize", fit);
  fd.ready.then(function () {
    fit();
    show(0);
  });
})();
