(() => {
  "use strict";
  const clips = [
    {
      id: 46,
      button: "Georgia maps",
      title: "Where do predictions match observations?",
      alt: "Three maps of Georgia compare Sentinel-2 observations, daily CropONet predictions and their differences in peanut fields during 2024.",
      caption:
        "The left map shows the red-edge chlorophyll index from Sentinel-2. Gray marks missing observations. The center map shows CropONet’s daily estimates. The right map shows where estimates fell below (blue) or above (red) the satellite readings.",
    },
    {
      id: 45,
      button: "Seasonal curves",
      title: "What happens between observations?",
      alt: "Scattered satellite readings above continuous daily curves for Georgia peanut fields, colored by planting date.",
      caption:
        "Each dot in the upper plot represents a clear satellite view. The curves below show daily estimates for individual fields. Color indicates planting date. The black curve shows the model’s statewide mean.",
    },
    {
      id: 43,
      button: "Field imagery",
      title: "What does the satellite measure?",
      alt: "A satellite image of Georgia farmland with peanut fields outlined in yellow alongside a map of their red-edge chlorophyll index.",
      caption:
        "Yellow outlines identify peanut fields in a satellite image. The image on the right combines observations over ten days to estimate the red-edge chlorophyll index within those fields. Gray marks areas without a clear view.",
    },
    {
      id: 41,
      button: "Field to state",
      title: "How much of Georgia can we see?",
      alt: "A statewide map of peanut-growing areas and a closer view of the same area over successive ten-day periods.",
      caption:
        "Each square on the state map covers five kilometers on a side. The close-up shows individual peanut fields in one of those squares. The ten-day views show how satellite coverage and canopy greenness change over the season.",
    },
  ];
  const films = {
    41: { src: "videos/croponet-field-to-state.mp4", poster: "images/research/croponet-field-to-state.jpg" },
    43: { src: "videos/croponet-field-imagery.mp4", poster: "images/research/croponet-field-imagery.jpg" },
    45: { src: "videos/croponet-seasonal-curves.mp4", poster: "images/research/croponet-seasonal-curves.jpg" },
    46: { src: "videos/croponet-georgia-maps.mp4", poster: "images/research/croponet-georgia-maps.jpg" },
  };
  const iconPlay = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 2L18 10L4 18Z"/></svg>';
  const iconPause = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 2h4v16H4zm8 0h4v16h-4z"/></svg>';
  function bindFilm() {
    const video = document.getElementById("movie"),
      box = document.getElementById("cropfilm");
    const play = document.getElementById("play"),
      seek = document.getElementById("seek"),
      timer = document.getElementById("timer");
    const expand = document.getElementById("expand"),
      choices = document.querySelectorAll("[data-clip]");
    const time = (t) => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
    function clock() {
      const d = Number.isFinite(video.duration) ? video.duration : 0;
      seek.max = d || 1;
      seek.value = video.currentTime;
      seek.setAttribute("aria-valuetext", time(video.currentTime) + " of " + time(d));
      timer.textContent = time(video.currentTime) + (d ? " / " + time(d) : "");
    }
    function playback() {
      play.innerHTML =
        video.paused || video.ended ? iconPlay + (video.ended ? "Replay" : "Play") : iconPause + "Pause";
    }
    function choose(i) {
      const item = clips[i],
        source = films[item.id];
      video.pause();
      choices.forEach((x, j) => x.setAttribute("aria-pressed", String(j === i)));
      document.getElementById("clip-title").textContent = item.title;
      document.getElementById("clip-caption").textContent = item.caption;
      video.setAttribute("aria-label", item.alt);
      video.poster = source.poster;
      video.src = source.src;
      video.load();
      clock();
      playback();
    }
    choices.forEach((b, i) => (b.onclick = () => choose(i)));
    play.onclick = () => {
      if (video.paused) {
        video.play().catch(() => {
          video.controls = true;
        });
      } else video.pause();
    };
    video.onclick = () => {
      if (!video.controls) play.click();
    };
    video.onloadedmetadata = video.ontimeupdate = clock;
    video.onplay = video.onpause = video.onended = playback;
    seek.oninput = () => {
      if (Number.isFinite(video.duration)) video.currentTime = Number(seek.value);
    };
    if (!box.requestFullscreen && !video.webkitEnterFullscreen) expand.hidden = true;
    expand.onclick = async () => {
      try {
        if (document.fullscreenElement) await document.exitFullscreen();
        else if (box.requestFullscreen) await box.requestFullscreen();
        else video.webkitEnterFullscreen();
      } catch (e) {
        video.controls = true;
      }
    };
    box.onfullscreenchange = () => {
      const msg = document.fullscreenElement ? "Exit full screen" : "Full screen";
      expand.setAttribute("aria-label", msg);
      expand.querySelector("span").textContent = msg;
    };
    video.controls = false;
    document.querySelector(".choices").hidden = false;
    document.querySelector(".playbar").hidden = false;
    clock();
    playback();
  }

  bindFilm();
})();
