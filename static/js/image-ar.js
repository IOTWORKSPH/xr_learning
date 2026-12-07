AFRAME.registerComponent('lesson-fit', {
  init() {
    const fit = () => {
      const mesh = this.el.getObject3D('mesh');
      if (!mesh || this.fitted) return;
      // MindAR initially hides anchors with a zero world matrix. Measure a detached
      // copy so that initial invisibility does not collapse the model's bounds.
      const isolated = mesh.clone();
      isolated.updateMatrixWorld(true);
      const box = new AFRAME.THREE.Box3().setFromObject(isolated);
      const size = box.getSize(new AFRAME.THREE.Vector3());
      const center = box.getCenter(new AFRAME.THREE.Vector3());
      mesh.position.sub(center);
      this.el.object3D.scale.setScalar(0.8 / Math.max(size.x, size.y, size.z, 0.001));
      this.fitted = true;
    };
    this.el.addEventListener('model-loaded', fit);
    fit();
  }
});

const scene = document.querySelector('a-scene');
const intro = document.querySelector('#camera-intro');
const start = document.querySelector('#start-camera');
const stop = document.querySelector('#stop-camera');
const status = document.querySelector('#camera-status');
let running = false;

function stopCamera() {
  try { scene.systems['mindar-image-system']?.stop(); } catch (_) { /* No camera/controller exists before first start. */ }
  document.querySelectorAll('video').forEach(video => video.srcObject?.getTracks().forEach(track => track.stop()));
  running = false;
  intro.hidden = false;
  stop.hidden = true;
  start.disabled = false;
  status.textContent = 'Camera stopped. You can start again when ready.';
}
scene.addEventListener('arReady', async () => {
  const video = scene.systems['mindar-image-system'].video;
  if (video) {
    video.muted = true;
    try { await video.play(); } catch (_) {
      stopCamera();
      status.textContent = 'Camera playback was blocked. Tap Start camera again to allow it.';
      return;
    }
  }
  running = true;
  intro.hidden = true;
  stop.hidden = false;
  status.textContent = 'Point the camera at the exact printed reference image.';
});
scene.addEventListener('arError', () => {
  stopCamera();
  status.textContent = 'Camera could not start. Check permission, HTTPS, and WebGL support.';
});
scene.querySelector('[mindar-image-target]').addEventListener('targetFound', () => { status.textContent = 'Image found. Keep it in view to explore the model.'; });
scene.querySelector('[mindar-image-target]').addEventListener('targetLost', () => { if (running) status.textContent = 'Find the printed image again. Try even lighting and a steady view.'; });
scene.querySelector('a-gltf-model').addEventListener('model-error', () => { status.textContent = 'The model could not load. Return to the lesson and try the 3D viewer.'; });
start.addEventListener('click', async () => {
  start.disabled = true;
  status.textContent = 'Starting camera…';
  try {
    if (!scene.hasLoaded) await new Promise(resolve => scene.addEventListener('loaded', resolve, {once:true}));
    await scene.systems['mindar-image-system'].start();
  } catch (error) {
    stopCamera();
    status.textContent = 'Camera could not start. Open in Safari or Chrome and allow camera access.';
  }
});
stop.addEventListener('click', stopCamera);
window.addEventListener('pagehide', stopCamera);
document.addEventListener('visibilitychange', () => { if (document.hidden && running) stopCamera(); });
