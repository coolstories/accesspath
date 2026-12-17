/* Shared helpers for AccessPath benchmark sites: run token handling, submission, confirmation.
 * All data entered on these pages is synthetic and only stored in the local benchmark server's memory. */
(function () {
  'use strict';
  const params = new URLSearchParams(location.search);
  const run = params.get('run') || sessionStorage.getItem('ap-run') || 'manual';
  sessionStorage.setItem('ap-run', run);
  const parts = location.pathname.split('/').filter(Boolean); // sites/<scenario>/<variant>
  const scenario = parts[1] || '';
  const variant = parts[2] || '';

  async function submit(fields) {
    const resp = await fetch('/sites/api/submit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ run, scenario, variant, fields }),
    });
    if (!resp.ok) throw new Error('submission failed: ' + resp.status);
    return resp.json();
  }

  /* Replace `form` with a confirmation message and move focus to it. */
  function confirmation(form, message, reference) {
    const box = document.createElement('div');
    box.className = 'status';
    box.setAttribute('role', 'status');
    box.tabIndex = -1;
    box.innerHTML = '<h2></h2><p></p>';
    box.querySelector('h2').textContent = message;
    box.querySelector('p').textContent = 'Reference number ' + reference + '. This is a synthetic test site; nothing was sent anywhere.';
    form.replaceWith(box);
    box.focus();
  }

  function showError(form, text) {
    let err = form.querySelector('.form-error');
    if (!err) {
      err = document.createElement('p');
      err.className = 'error form-error';
      err.setAttribute('role', 'alert');
      form.prepend(err);
    }
    err.textContent = text;
  }

  /* Wire a form: collect() returns {fields} or a string error; message is shown on success. */
  function wire(form, collect, message) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fields = collect();
      if (typeof fields === 'string') { showError(form, fields); return; }
      try {
        const res = await submit(fields);
        confirmation(form, message, res.reference);
      } catch (err) {
        showError(form, 'Something went wrong. Please try again.');
      }
    });
  }

  function val(id) {
    const el = document.getElementById(id);
    return el ? el.value.trim() : '';
  }

  /* Convert MM/DD/YYYY to YYYY-MM-DD (or '' if invalid). */
  function isoFromUS(text) {
    const m = String(text || '').trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
    if (!m) return '';
    return `${m[3]}-${m[1].padStart(2, '0')}-${m[2].padStart(2, '0')}`;
  }

  window.Bench = { run, scenario, variant, submit, confirmation, showError, wire, val, isoFromUS };
})();
