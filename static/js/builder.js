(() => {
  const root = document.querySelector('.eb-builder');
  if (!root) return;
  const form = root.querySelector('#experience-form');
  const panels = [...root.querySelectorAll('.eb-step')];
  const next = root.querySelector('[data-builder-next]');
  const back = root.querySelector('[data-builder-back]');
  const caption = root.querySelector('[data-step-caption]');
  const state = root.querySelector('[data-save-state]');
  const examples = JSON.parse(document.querySelector('#builder-examples').textContent);
  const values = { title: 'Your lesson title goes here', goal: 'Your learning goal will appear here.', explanation: 'The story you write will appear here. A few clear sentences are a wonderful beginning.', question: 'What would you like your students to think about?' };
  let step = 1;
  let dirty = false;
  const text = (selector, value) => root.querySelectorAll(selector).forEach(el => { el.textContent = value; });
  const field = name => form.elements.namedItem(name);

  function refresh() {
    form.querySelectorAll('[data-preview]').forEach(input => {
      const name = input.dataset.preview;
      text(`[data-preview-text="${name}"]`, input.value.trim() || values[name]);
    });
    text('[data-review="title"]', field('title').value.trim() || 'Add a lesson name');
    text('[data-review="goal"]', field('learning_goal').value.trim() || 'You can add a learning goal later.');
    const words = field('explanation').value.trim().split(/\s+/).filter(Boolean).length;
    text('[data-review="story"]', words ? `${words} words in your learning story${field('reflection_question').value.trim() ? ' · Reflection question included' : ''}` : 'You can add your explanation later.');
    const trigger = field('trigger_type').value;
    text('[data-review="access"]', {qr:'A QR code',image:'A printed image',both:'QR code + printed image',object:'Object recognition (planned)'}[trigger] || 'Choose an opening method');
    root.querySelectorAll('[data-count-for]').forEach(el => {
      const input = document.getElementById(el.dataset.countFor);
      el.textContent = input.id === 'id_title' ? `${input.value.length} / 200 characters` : `${words} words · Short, clear paragraphs work beautifully.`;
    });
  }

  function showStep(number, focus = true) {
    step = Math.max(1, Math.min(4, number));
    root.dataset.step = String(step);
    panels.forEach(panel => { panel.hidden = Number(panel.dataset.step) !== step; });
    root.querySelectorAll('.eb-steps [data-step-target]').forEach(link => {
      const n = Number(link.dataset.stepTarget);
      link.dataset.state = n < step ? 'past' : n === step ? 'active' : 'future';
      if (n === step) link.setAttribute('aria-current','step'); else link.removeAttribute('aria-current');
    });
    back.disabled = step === 1;
    next.hidden = step === 4;
    const labels = ['','Next: learning content','Next: student access','Next: review lesson'];
    next.textContent = `${labels[step] || 'Next'} →`;
    caption.textContent = `Step ${step} of 4 · Your draft stays private`;
    refresh();
    if (focus) document.getElementById(`heading-step-${step}`).focus({preventScroll:false});
  }

  function validPanel(panel) {
    const invalid = [...panel.querySelectorAll('input,textarea,select')].find(input => !input.checkValidity());
    if (!invalid) return true;
    showStep(Number(panel.dataset.step), false);
    invalid.reportValidity();
    return false;
  }

  root.querySelectorAll('[data-step-target]').forEach(link => link.addEventListener('click', event => {
    event.preventDefault();
    showStep(Number(link.dataset.stepTarget));
  }));
  next.addEventListener('click', () => { if (validPanel(panels[step - 1])) showStep(step + 1); });
  back.addEventListener('click', () => showStep(step - 1));
  function changed() {
    dirty = true;
    state.textContent = 'Unsaved changes';
    state.classList.add('eb-unsaved');
    refresh();
  }
  form.addEventListener('input', changed);
  form.addEventListener('change', changed);
  root.querySelectorAll('[data-example]').forEach(button => button.addEventListener('click', () => {
    const example = examples[button.dataset.example];
    let added = false;
    Object.entries(example).forEach(([name,value]) => {
      if (!field(name).value.trim()) { field(name).value = value; added = true; }
    });
    text('.eb-example-status', added ? 'Example added to empty fields. Make it your own.' : 'Your words are already here. Nothing was replaced.');
    if (added) changed();
  }));
  root.querySelector('[data-writing-outline]').addEventListener('click', () => {
    const input = field('explanation');
    if (input.value.trim()) {
      text('.eb-outline-status','Your story is already here. Try the headings: What it is, How it works, What to notice.');
      return;
    }
    input.value = 'What it is\n\nHow it works\n\nWhat to notice\n';
    input.focus();
    changed();
  });
  form.noValidate = true;
  form.addEventListener('submit', event => {
    if (!event.submitter?.formNoValidate && !panels.every(validPanel)) { event.preventDefault(); return; }
    dirty = false;
    state.textContent = 'Saving your draft…';
  });
  root.querySelector('.eb-errors')?.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link) return;
    const input = document.querySelector(link.getAttribute('href'));
    if (input) { event.preventDefault(); showStep(Number(input.closest('[data-step]').dataset.step),false); input.focus(); }
  });
  window.addEventListener('beforeunload', event => { if (dirty) { event.preventDefault(); event.returnValue = ''; } });
  root.classList.add('eb-enhanced');
  showStep(Number(root.dataset.initialStep) || 1, false);
})();
