const copyLink = document.querySelector('#copy-lesson-link');
copyLink?.addEventListener('click', async () => {
  const input = document.querySelector('#learner-link');
  const status = document.querySelector('#share-copy-status');
  try {
    await navigator.clipboard.writeText(input.value);
    status.textContent = 'Link copied. Share it with your learners.';
  } catch (_) {
    input.focus();
    input.select();
    status.textContent = 'Link selected. Use your device’s Copy command to copy it.';
  }
});
