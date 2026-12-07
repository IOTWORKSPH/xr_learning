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
      this.markers = (window.XRLearningHotspots?.points || []).map((point, index) => {
        const marker = new AFRAME.THREE.Object3D();
        marker.position.fromArray(point.position).sub(center);
        this.el.object3D.add(marker);
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'hp-dot';
        button.textContent = String(index + 1);
        button.dataset.hotspotId = point.id;
        button.setAttribute('aria-label', `${index + 1}. ${point.label}`);
        button.setAttribute('aria-pressed', 'false');
        button.hidden = true;
        button.addEventListener('click', () => window.XRLearningHotspots.open(point.id, button));
        document.querySelector('#ar-hotspot-dots').appendChild(button);
        return {marker, button, projected: new AFRAME.THREE.Vector3()};
      });
      this.fitted = true;
    };
    this.el.addEventListener('model-loaded', fit);
    fit();
  },
  tick() {
    if (!this.markers?.length) return;
    const camera = this.el.sceneEl.camera;
    const visible = running && this.el.parentEl.object3D.visible && camera;
    const rect = this.el.sceneEl.canvas?.getBoundingClientRect();
    this.markers.forEach(({marker, button, projected}) => {
      if (!visible || !rect) { button.hidden = true; return; }
      marker.getWorldPosition(projected).project(camera);
      button.hidden = projected.z < -1 || projected.z > 1 || Math.abs(projected.x) > 1 || Math.abs(projected.y) > 1;
      button.style.left = `${rect.left + (projected.x + 1) * rect.width / 2}px`;
      button.style.top = `${rect.top + (1 - projected.y) * rect.height / 2}px`;
    });
  }
});

const scene = document.querySelector('a-scene');
const intro = document.querySelector('#camera-intro');
const start = document.querySelector('#start-camera');
const stop = document.querySelector('#stop-camera');
const status = document.querySelector('#camera-status');
const cameraChoice = document.querySelector('#camera-choice');
const cameraPicker = document.querySelector('#camera-picker');
const errorPanel = document.querySelector('#camera-error');
const errorTitle = document.querySelector('#camera-error-title');
const errorHelp = document.querySelector('#camera-error-help');
const errorDetails = document.querySelector('#camera-error-details');
let running = false;
let pending = false;
let generation = 0;
let activeAttempt = 0;
const disposedControllers = new WeakSet();

async function listCameras() {
  try {
    const selected = cameraChoice.value;
    const devices = (await navigator.mediaDevices?.enumerateDevices())?.filter(device => device.kind === 'videoinput') || [];
    cameraChoice.replaceChildren(new Option('Automatic camera', ''));
    devices.forEach((device, index) => cameraChoice.add(new Option(device.label || `Camera ${index + 1}`, device.deviceId)));
    if ([...cameraChoice.options].some(option => option.value === selected)) cameraChoice.value = selected;
    cameraPicker.hidden = devices.length === 0;
  } catch (_) { cameraPicker.hidden = true; }
}
function releaseCamera() {
  const system = scene.systems['mindar-image-system'];
  if (system?.controller && !disposedControllers.has(system.controller)) {
    disposedControllers.add(system.controller);
    try { system.controller.stopProcessVideo(); } catch (_) { /* Controller may still be initializing. */ }
    try { system.controller.dispose(); } catch (_) { /* Already released. */ }
  }
  document.querySelectorAll('.em-camera-scene video').forEach(video => {
    video.pause();
    XRLearningCamera.release(video.srcObject);
    video.srcObject = null;
    video.remove();
  });
  const anchor = scene.querySelector('[mindar-image-target]');
  if (anchor) anchor.object3D.visible = false;
}
function stopCamera() {
  generation++;
  running = false;
  releaseCamera();
  window.XRLearningHotspots?.close(false);
  intro.hidden = false;
  stop.hidden = true;
  start.disabled = pending;
  status.textContent = pending ? 'Camera cancelled. Finishing cleanup...' : 'Camera stopped. You can start again when ready.';
}
function showError(error, phase = 'camera') {
  stopCamera();
  const message = XRLearningCamera.explain(error, phase);
  errorTitle.textContent = message.title;
  errorHelp.textContent = message.help;
  // Browser messages are displayed only as text, never injected as HTML.
  errorDetails.textContent = `${phase} / ${error?.name || 'UnknownError'}: ${error?.message || 'No additional details provided.'}`;
  errorPanel.hidden = false;
  status.textContent = message.title;
}
function installCameraSource(system) {
  // MindAR 1.2.5's default camera handler emits only VIDEO_FAIL and discards
  // the useful DOMException. Retain the SDK controller and supply our camera.
  system._startVideo = async function () {
    const attempt = generation;
    let phase = 'camera';
    let stream;
    try {
      stream = await XRLearningCamera.open(navigator.mediaDevices, cameraChoice.value);
      if (attempt !== generation) return;
      const video = document.createElement('video');
      video.autoplay = true;
      video.muted = true;
      video.playsInline = true;
      video.style.cssText = 'position:absolute;top:0;left:0;z-index:-2';
      this.video = video;
      this.container.appendChild(video);
      const metadata = new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(Object.assign(new Error('The camera delivered no video frames.'), {name:'NotReadableError'})), 12000);
        video.addEventListener('loadedmetadata', () => { clearTimeout(timer); resolve(); }, {once:true});
        video.addEventListener('error', () => { clearTimeout(timer); reject(Object.assign(new Error('Camera video failed.'), {name:'NotReadableError'})); }, {once:true});
      });
      video.srcObject = stream;
      await metadata;
      if (attempt !== generation) return;
      video.width = video.videoWidth;
      video.height = video.videoHeight;
      try { await video.play(); } catch (error) { throw Object.assign(new Error(error.message), {name:'PlaybackError'}); }
      listCameras();
      phase = 'tracking';
      await this._startAR();
    } catch (error) {
      if (attempt === generation) showError(error, phase);
    } finally {
      if (attempt !== generation) {
        XRLearningCamera.release(stream);
        releaseCamera();
      }
      pending = false;
      start.disabled = false;
    }
  };
}
scene.addEventListener('arReady', () => {
  if (!pending || activeAttempt !== generation) { releaseCamera(); return; }
  running = true;
  intro.hidden = true;
  stop.hidden = false;
  status.textContent = 'Point the camera at the exact printed reference image.';
});
scene.addEventListener('arError', event => showError(Object.assign(new Error(event.detail?.message || 'The tracker could not initialize.'), {name:event.detail?.error || 'TrackingError'}), 'tracking'));
scene.querySelector('[mindar-image-target]').addEventListener('targetFound', () => { if (running) status.textContent = 'Image found. Keep it in view to explore the model.'; });
scene.querySelector('[mindar-image-target]').addEventListener('targetLost', () => { if (running) status.textContent = 'Find the printed image again. Try even lighting and a steady view.'; window.XRLearningHotspots?.close(false); });
scene.querySelector('a-gltf-model').addEventListener('model-error', () => { status.textContent = 'The model could not load. Return to the lesson and try the 3D viewer.'; });
start.addEventListener('click', async () => {
  if (pending || running) return;
  activeAttempt = ++generation;
  pending = true;
  start.disabled = true;
  stop.hidden = false;
  errorPanel.hidden = true;
  status.textContent = 'Starting camera...';
  try {
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) throw Object.assign(new Error('Camera access requires a secure supported browser.'), {name:'CameraUnsupportedError'});
    if (!scene.hasLoaded) await new Promise(resolve => scene.addEventListener('loaded', resolve, {once:true}));
    if (activeAttempt !== generation) { pending = false; start.disabled = false; return; }
    const context = scene.renderer?.getContext();
    if (!context || context.isContextLost()) throw Object.assign(new Error('A WebGL graphics context is not available.'), {name:'WebGLUnavailableError'});
    const system = scene.systems['mindar-image-system'];
    installCameraSource(system);
    system.start();
  } catch (error) {
    pending = false;
    showError(error);
  }
});
stop.addEventListener('click', stopCamera);
window.addEventListener('pagehide', stopCamera);
document.addEventListener('visibilitychange', () => { if (document.hidden && (running || pending)) stopCamera(); });
listCameras();
