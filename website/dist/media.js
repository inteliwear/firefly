'use strict';
const tour = document.querySelector('#walkthrough');
const chapters = [...document.querySelectorAll('.chapters button')];
chapters.forEach(button => button.addEventListener('click', () => {
  const start = () => {
    tour.currentTime = Number(button.dataset.time);
    tour.play().catch(() => {});
  };
  if (tour.readyState >= 1) start();
  else { tour.addEventListener('loadedmetadata', start, {once:true}); tour.load(); }
}));
tour.addEventListener('timeupdate', () => {
  const current = chapters.findLastIndex(b => Number(b.dataset.time) <= tour.currentTime);
  chapters.forEach((b, i) => b.setAttribute('aria-pressed', String(i === current)));
});
// Keep the soundtrack singular when moving between films. All films start on demand.
document.querySelectorAll('video').forEach(video => video.addEventListener('play', () => {
  document.querySelectorAll('video').forEach(other => { if (other !== video) other.pause(); });
}));
