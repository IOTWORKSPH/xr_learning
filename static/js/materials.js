import {Compiler} from '../vendor/mindar/mindar-image.prod.js';

const form = document.querySelector('#prepare-target');
form?.addEventListener('submit', async event => {
  event.preventDefault();
  const button = document.querySelector('#prepare-button');
  const status = document.querySelector('#compile-status');
  const option = document.querySelector('#target-photo').selectedOptions[0];
  button.disabled = true;
  status.textContent = 'Loading your reference photo…';
  try {
    const image = new Image();
    image.src = option.dataset.url;
    await image.decode();
    const compiler = new Compiler();
    const result = await compiler.compileImageTargets([image], progress => {
      status.textContent = `Preparing image features · ${Math.round(progress)}%. Keep this page open.`;
    });
    const points = result[0]?.matchingData?.reduce((count, level) => count + (level.maximaPoints?.length || 0) + (level.minimaPoints?.length || 0), 0) || 0;
    if (points < 20) throw new Error('This photo has too little detail. Try a sharper image with more texture.');
    const bytes = await compiler.exportData();
    const data = new FormData(form);
    data.append('target', new Blob([bytes], {type:'application/octet-stream'}), 'target.mind');
    status.textContent = 'Saving your prepared image…';
    const response = await fetch(form.action, {method:'POST', body:data, credentials:'same-origin', headers:{'X-Requested-With':'fetch'}});
    const payload = await response.json();
    if (!response.ok) throw new Error(Object.values(payload.errors || {}).flat().map(error => error.message).join(' ') || 'The target could not be saved.');
    window.location.reload();
  } catch (error) {
    status.textContent = `Preparation did not finish. ${error.message || 'Try a desktop browser with WebGL enabled.'}`;
    button.disabled = false;
  }
});
