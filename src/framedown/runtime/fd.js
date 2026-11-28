// framedown runtime: deterministic seek over a paused Web Animations timeline.
// Contract: specs/api/framedown-api-v1.md section E (window.__fd).
// Rules: no clock reads, no randomness, no network, animations never run on their own.
(function () {
  "use strict";

  var data = JSON.parse(document.getElementById("fd-timeline").textContent);
  var fps = data.fps;
  var duration = data.duration;
  // An external host (HyperFrames) shows and hides scene clips itself.
  var manageVisibility = !data.host;

  function quantize(t) {
    return Math.round(t * fps) / fps;
  }

  var scenes = data.scenes.map(function (s) {
    return {
      id: s.id,
      start: s.start,
      visibleEnd: s.visible_end,
      el: document.querySelector('[data-scene="' + s.id + '"]'),
    };
  });

  var animations = [];
  data.animations.forEach(function (spec) {
    var targets = document.querySelectorAll(spec.target);
    for (var i = 0; i < targets.length; i++) {
      var animation = targets[i].animate(spec.keyframes, {
        duration: spec.duration * 1000,
        delay: spec.start * 1000,
        fill: "both",
        easing: spec.easing,
      });
      animation.pause();
      animations.push(animation);
    }
  });

  // Image sequences: <img data-fd-frames='{"start": s, "fps": n, "srcs": [...], "loop": false}'>
  var sequences = Array.prototype.map.call(document.querySelectorAll("img[data-fd-frames]"), function (img) {
    var spec = JSON.parse(img.getAttribute("data-fd-frames"));
    return { img: img, start: spec.start, fps: spec.fps, srcs: spec.srcs, loop: !!spec.loop };
  });

  // Burned captions: <div data-fd-captions='[{"start": s, "end": e, "text": "..."}]'>
  var captionBoxes = Array.prototype.map.call(document.querySelectorAll("[data-fd-captions]"), function (el) {
    return { el: el, cues: JSON.parse(el.getAttribute("data-fd-captions")), current: null };
  });

  function sequenceIndex(seq, t) {
    var index = Math.floor((t - seq.start) * seq.fps + 1e-6);
    var count = seq.srcs.length;
    if (index < 0) return 0;
    if (index >= count) return seq.loop ? index % count : count - 1;
    return index;
  }

  function seek(time) {
    var t = Math.min(Math.max(quantize(Number(time) || 0), 0), duration);
    var last = scenes.length - 1;
    scenes.forEach(function (scene, i) {
      if (!manageVisibility) return;
      var visible = t >= scene.start && (t < scene.visibleEnd || (i === last && t <= scene.visibleEnd));
      scene.el.style.visibility = visible ? "visible" : "hidden";
    });
    var ms = t * 1000;
    for (var i = 0; i < animations.length; i++) {
      animations[i].currentTime = ms;
    }
    var pending = [];
    sequences.forEach(function (seq) {
      var src = seq.srcs[sequenceIndex(seq, t)];
      if (seq.img.getAttribute("src") !== src) {
        seq.img.setAttribute("src", src);
        pending.push(seq.img.decode().catch(function () {}));
      }
    });
    captionBoxes.forEach(function (box) {
      var cue = null;
      for (var c = 0; c < box.cues.length; c++) {
        if (t >= box.cues[c].start && t < box.cues[c].end) {
          cue = box.cues[c];
          break;
        }
      }
      if (cue !== box.current) {
        box.current = cue;
        box.el.textContent = cue ? cue.text : "";
        box.el.style.visibility = cue ? "visible" : "hidden";
      }
    });
    return Promise.all(pending).then(function () {});
  }

  var fontLoads = [];
  document.fonts.forEach(function (face) {
    fontLoads.push(face.load().catch(function () {}));
  });
  var imageLoads = Array.prototype.map.call(document.images, function (img) {
    return img.getAttribute("src") ? img.decode().catch(function () {}) : null;
  });

  var ready = Promise.all(fontLoads.concat(imageLoads))
    .then(function () {
      return document.fonts.ready;
    })
    .then(function () {
      return seek(0);
    });

  window.__fd = {
    version: 1,
    duration: duration,
    fps: fps,
    frames: data.frames,
    width: data.width,
    height: data.height,
    ready: ready,
    seek: seek,
    frameTime: function (k) {
      return k / fps;
    },
  };
})();
