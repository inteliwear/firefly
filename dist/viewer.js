import './vendor/model-viewer-4.4.0.min.js';

const model = document.querySelector('#board-model');
const status = document.querySelector('#model-status');
const controls = [...document.querySelectorAll('[data-view]')];
const views = {angled: '-35deg 40deg 145%', top: '0deg 0deg 135%', bottom: '180deg 180deg 135%'};

model.addEventListener('load', () => {
  model.querySelector('.model-progress').hidden = true;
  status.textContent = 'Ready to explore';
  status.classList.add('model-ready');
  controls.forEach(button => { button.disabled = false; });
});
model.addEventListener('error', () => {
  model.querySelector('.model-progress').hidden = true;
  status.textContent = 'The 3D view could not load. You can still download the model below.';
  status.classList.remove('model-ready');
});
controls.forEach(button => button.addEventListener('click', () => {
  model.cameraOrbit = views[button.dataset.view];
  model.cameraTarget = 'auto auto auto';
  model.fieldOfView = '30deg';
  // Reapply an unchanged preset after the user drags or zooms.
  model.requestUpdate('cameraOrbit');
  model.requestUpdate('cameraTarget');
  model.requestUpdate('fieldOfView');
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) model.jumpCameraToGoal();
  controls.forEach(control => control.setAttribute('aria-pressed', String(control === button)));
}));
model.addEventListener('camera-change', event => {
  if (event.detail.source === 'user-interaction') {
    controls.forEach(button => button.setAttribute('aria-pressed', 'false'));
  }
});
