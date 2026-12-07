/* Camera access is kept separate from the pinned tracking SDK so failures retain
   their browser error names and desktop webcams can be selected explicitly. */
(function (root) {
  const release = stream => stream?.getTracks().forEach(track => track.stop());
  async function open(media, deviceId = '') {
    if (!media?.getUserMedia) throw Object.assign(new Error('Camera API unavailable'), {name:'CameraUnsupportedError'});
    try {
      return await media.getUserMedia({audio:false, video:deviceId ? {deviceId:{exact:deviceId}} : {facingMode:{ideal:'environment'}}});
    } catch (error) {
      // Never retry a denial or a busy device with another permission request.
      if (!['NotFoundError','OverconstrainedError'].includes(error.name)) throw error;
      return media.getUserMedia({audio:false, video:true});
    }
  }
  function explain(error, phase = 'camera') {
    const name = error?.name || 'UnknownError';
    if (phase === 'tracking') return {
      title:'The camera opened, but image AR could not load.',
      help:'Return to the lesson and retry. If the problem repeats, use the 3D viewer and send the technical details to your teacher.'
    };
    const errors = {
      NotAllowedError:['Camera access was blocked.', 'Allow Camera for this site using the icon beside the address bar. If you already allowed it, check Windows Camera privacy settings and allow desktop apps to use the camera.'],
      PermissionDeniedError:['Camera access was blocked.', 'Allow Camera for this site and check your operating system camera privacy settings.'],
      NotReadableError:['Your webcam could not be opened.', 'Close apps or other tabs using the camera, such as Teams, Zoom, OBS, or Windows Camera. Check the physical camera switch and Windows Camera privacy settings, then retry.'],
      TrackStartError:['Your webcam could not be opened.', 'Close other camera apps, check the camera switch and operating system privacy settings, then retry.'],
      NotFoundError:['No available camera was found.', 'Connect or enable your webcam. If multiple cameras are listed, choose the working webcam and retry.'],
      OverconstrainedError:['The selected camera is unavailable.', 'Reconnect your webcam or choose a different camera, then retry.'],
      SecurityError:['Camera use is disabled by browser or system settings.', 'Open this HTTPS page directly in Edge, Chrome, or Safari and check site and system camera permissions.'],
      CameraUnsupportedError:['This browser cannot access a camera.', 'Open the HTTPS lesson directly in a current version of Edge, Chrome, or Safari. You can still use the lesson’s 3D viewer.'],
      AbortError:['Camera startup was interrupted.', 'Close other camera apps and retry. If needed, reconnect the webcam or restart your browser.'],
      WebGLUnavailableError:['3D camera tracking is unavailable.', 'Enable graphics acceleration in your browser and restart it, or try another supported browser. The lesson’s photos remain available.'],
      PlaybackError:['Camera video could not play.', 'Retry camera access. If it still fails, open the lesson directly in another supported browser.']
    };
    const [title, help] = errors[name] || ['Camera startup did not finish.', 'Retry or choose another webcam. Open the technical details below if you need help.'];
    return {title, help};
  }
  root.XRLearningCamera = {open, release, explain};
})(globalThis);
