/* The SDK chooses WebXR, Android Scene Viewer, or Apple Quick Look. */
const lessonModel = document.querySelector('#learning-model');
const surfaceStatus = document.querySelector('#surface-ar-status');
if (lessonModel && surfaceStatus) {
  const button = lessonModel.querySelector('[slot="ar-button"]');
  let freshUntil = performance.now() + (Number(lessonModel.dataset.arTokenMaxAge) - 120) * 1000;
  lessonModel.addEventListener('ar-source-renewed', event => {
    freshUntil = performance.now() + (Number(event.detail.maxAge) - 120) * 1000;
    retryMessage = false;
    describe();
  });
  let refreshing = false;
  let retryMessage = false;
  const describe = () => {
    if (!lessonModel.loaded || refreshing || retryMessage) return;
    surfaceStatus.textContent = lessonModel.canActivateAR
      ? 'Tap Place in my space. Your device will choose an available AR viewer; Android may open Google Scene Viewer.'
      : 'Surface AR is not available in this browser. Rotate the 3D model, open on a supported phone or tablet, or try the printed-image activity.';
  };
  lessonModel.addEventListener('load', () => { describe(); setTimeout(describe, 700); });
  lessonModel.addEventListener('error', () => {
    surfaceStatus.textContent = 'The model could not load. Refresh this lesson to renew its secure model link.';
  });
  lessonModel.addEventListener('ar-status', event => {
    if (event.detail.status === 'failed') {
      surfaceStatus.textContent = 'AR could not open. On Android, try Chrome and check Google Play Services for AR. On iPhone or iPad, try Safari. The 3D viewer remains available.';
    } else if (event.detail.status === 'session-started') {
      surfaceStatus.textContent = 'Move your device slowly to find a well-lit surface.';
    } else if (event.detail.status === 'not-presenting') describe();
  });
  // Native apps fetch outside the browser session. Refresh a stale capability
  // before handing off, then require a fresh tap to preserve the user gesture.
  button.addEventListener('click', async event => {
    if (!refreshing && performance.now() < freshUntil) return;
    event.preventDefault();
    event.stopPropagation();
    if (refreshing) return;
    refreshing = true;
    lessonModel.dataset.arRefreshing = "true";
    retryMessage = false;
    button.disabled = true;
    surfaceStatus.textContent = 'Refreshing your secure AR model link...';
    try {
      const response = await fetch(lessonModel.dataset.arSourceUrl, {credentials:'same-origin', cache:'no-store'});
      if (!response.ok || response.redirected) throw new Error('Reopen the lesson and sign in again if requested.');
      const source = await response.json();
      if (!source.url || new URL(source.url, location.href).origin !== location.origin) throw new Error('The model link could not be renewed.');
      const loaded = new Promise((resolve, reject) => {
        const timer = setTimeout(() => { cleanup(); reject(new Error('The model is taking too long to load. Refresh the lesson.')); }, 25000);
        const cleanup = () => { clearTimeout(timer); lessonModel.removeEventListener('load', done); lessonModel.removeEventListener('error', fail); };
        const done = () => { cleanup(); resolve(); };
        const fail = () => { cleanup(); reject(new Error('The model could not load. Refresh the lesson.')); };
        lessonModel.addEventListener('load', done, {once:true});
        lessonModel.addEventListener('error', fail, {once:true});
      });
      lessonModel.src = source.url;
      await loaded;
      freshUntil = performance.now() + (source.max_age - 120) * 1000;
      retryMessage = true;
      surfaceStatus.textContent = 'AR model ready. Tap Place in my space again to open it.';
    } catch (error) {
      retryMessage = true;
      surfaceStatus.textContent = `AR link could not refresh. ${error.message}`;
    } finally {
      refreshing = false;
      lessonModel.dataset.arRefreshing = "false";
      button.disabled = false;
    }
  });
  customElements.whenDefined('model-viewer').then(() => { describe(); setTimeout(describe, 1000); });
}
