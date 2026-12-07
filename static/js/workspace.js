document.querySelectorAll('.ws-switcher').forEach((form) => {
  const select = form.querySelector('select[name="workspace"]');
  if (!select) return;
  select.addEventListener('change', () => {
    if (form.dataset.submitting) return;
    form.dataset.submitting = 'true';
    if (form.requestSubmit) form.requestSubmit();
    else form.submit();
  });
  form.classList.add('ws-auto-switch');
});
