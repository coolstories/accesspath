/* Reusable widgets for the benchmark sites.
 *
 * Each widget has an accessible implementation following the WAI-ARIA Authoring Practices
 * and, where a scenario needs it, a deliberately flawed "pointer" implementation that mirrors
 * defects commonly seen in production code. Which variant a page uses is fixed in its HTML. */
(function () {
  'use strict';
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const DOW = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
  const pad = (n) => String(n).padStart(2, '0');
  const us = (d) => `${pad(d.getMonth() + 1)}/${pad(d.getDate())}/${d.getFullYear()}`;
  const parseUS = (t) => { const m = String(t || '').match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/); return m ? new Date(+m[3], +m[1] - 1, +m[2]) : null; };
  const sameDay = (a, b) => a && b && a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
  const longLabel = (d) => `${MONTHS[d.getMonth()]} ${d.getDate()}, ${d.getFullYear()}`;

  /* ------------------------------------------------------------------ date picker */
  function datePicker(opts) {
    const input = opts.input;
    const initial = (opts.initialMonth || '2026-08').split('-').map(Number);
    let view = new Date(initial[0], initial[1] - 1, 1);
    let picked = parseUS(input.value);
    let pop = null;

    function monthGrid() {
      const first = new Date(view.getFullYear(), view.getMonth(), 1);
      const start = new Date(first); start.setDate(1 - first.getDay());
      const weeks = [];
      for (let w = 0; w < 6; w++) {
        const row = [];
        for (let i = 0; i < 7; i++) { const d = new Date(start); d.setDate(start.getDate() + w * 7 + i); row.push(d); }
        weeks.push(row);
      }
      return weeks;
    }

    function commit(d) {
      picked = d;
      input.value = us(d);
      input.dispatchEvent(new Event('change', { bubbles: true }));
      close(true);
    }

    function close(returnFocus) {
      if (!pop) return;
      pop.remove();
      pop = null;
      if (opts.mode === 'apg' && opts.button) {
        opts.button.setAttribute('aria-expanded', 'false');
        if (returnFocus) opts.button.focus();
      }
    }

    /* ---- flawed pointer-only calendar ---- */
    function renderPointer() {
      pop.innerHTML = '';
      const head = document.createElement('div'); head.className = 'cal-head';
      const prev = document.createElement('span'); prev.className = 'cal-nav'; prev.textContent = '‹'; prev.title = 'Previous month';
      const label = document.createElement('div'); label.textContent = `${MONTHS[view.getMonth()]} ${view.getFullYear()}`;
      const next = document.createElement('span'); next.className = 'cal-nav'; next.textContent = '›'; next.title = 'Next month';
      prev.addEventListener('click', (e) => { e.stopPropagation(); view = new Date(view.getFullYear(), view.getMonth() - 1, 1); renderPointer(); });
      next.addEventListener('click', (e) => { e.stopPropagation(); view = new Date(view.getFullYear(), view.getMonth() + 1, 1); renderPointer(); });
      head.append(prev, label, next);
      const table = document.createElement('table');
      table.innerHTML = '<thead><tr>' + DOW.map((d) => `<th>${d}</th>`).join('') + '</tr></thead>';
      const tb = document.createElement('tbody');
      for (const week of monthGrid()) {
        const tr = document.createElement('tr');
        for (const d of week) {
          const td = document.createElement('td');
          if (d.getMonth() !== view.getMonth()) { td.className = 'outside'; td.textContent = ''; tr.append(td); continue; }
          const cell = document.createElement('div');
          cell.className = 'day'; cell.textContent = d.getDate();
          if (sameDay(d, picked)) td.classList.add('selected');
          cell.addEventListener('click', (e) => { e.stopPropagation(); commit(d); });
          td.append(cell); tr.append(td);
        }
        tb.append(tr);
      }
      table.append(tb);
      pop.append(head, table);
    }

    function openPointer() {
      if (pop) return;
      pop = document.createElement('div');
      pop.className = 'calendar';
      pop.addEventListener('mousedown', (e) => e.preventDefault()); // keep input focus while clicking
      renderPointer();
      input.parentElement.append(pop);
    }

    /* ---- accessible APG date picker dialog ---- */
    let focusDate = null;
    function renderApg() {
      pop.innerHTML = '';
      const head = document.createElement('div'); head.className = 'cal-head';
      const prev = document.createElement('button'); prev.type = 'button'; prev.className = 'cal-nav'; prev.setAttribute('aria-label', 'Previous month'); prev.textContent = '‹';
      const h = document.createElement('h2'); h.id = input.id + '-cal-label'; h.setAttribute('aria-live', 'polite'); h.style.fontSize = '15px'; h.style.margin = '0';
      h.textContent = `${MONTHS[view.getMonth()]} ${view.getFullYear()}`;
      const next = document.createElement('button'); next.type = 'button'; next.className = 'cal-nav'; next.setAttribute('aria-label', 'Next month'); next.textContent = '›';
      prev.addEventListener('click', () => moveMonth(-1, false));
      next.addEventListener('click', () => moveMonth(1, false));
      head.append(prev, h, next);
      const table = document.createElement('table'); table.setAttribute('role', 'grid'); table.setAttribute('aria-labelledby', h.id);
      table.innerHTML = '<thead><tr>' + DOW.map((d) => `<th scope="col" abbr="${d}">${d}</th>`).join('') + '</tr></thead>';
      const tb = document.createElement('tbody');
      for (const week of monthGrid()) {
        const tr = document.createElement('tr');
        for (const d of week) {
          const td = document.createElement('td');
          if (d.getMonth() !== view.getMonth()) { td.className = 'outside'; tr.append(td); continue; }
          td.textContent = d.getDate();
          td.dataset.date = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
          td.setAttribute('aria-label', longLabel(d));
          td.tabIndex = sameDay(d, focusDate) ? 0 : -1;
          if (sameDay(d, picked)) td.setAttribute('aria-selected', 'true');
          td.addEventListener('click', () => commit(d));
          td.addEventListener('keydown', onGridKey);
          tr.append(td);
        }
        tb.append(tr);
      }
      table.append(tb);
      const actions = document.createElement('div'); actions.className = 'cal-actions';
      const cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'secondary'; cancel.textContent = 'Cancel';
      cancel.addEventListener('click', () => close(true));
      actions.append(cancel);
      pop.append(head, table, actions);
    }

    function focusCell() {
      const cell = pop && pop.querySelector(`td[data-date="${focusDate.getFullYear()}-${pad(focusDate.getMonth() + 1)}-${pad(focusDate.getDate())}"]`);
      if (cell) cell.focus();
    }

    function setFocusDate(d) {
      const monthChanged = d.getMonth() !== view.getMonth() || d.getFullYear() !== view.getFullYear();
      focusDate = d;
      if (monthChanged) view = new Date(d.getFullYear(), d.getMonth(), 1);
      renderApg();
      focusCell();
    }

    function moveMonth(delta, keepFocusInGrid) {
      const d = new Date(focusDate.getFullYear(), focusDate.getMonth() + delta, 1);
      const last = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
      d.setDate(Math.min(focusDate.getDate(), last));
      focusDate = d;
      view = new Date(d.getFullYear(), d.getMonth(), 1);
      renderApg();
      if (keepFocusInGrid) focusCell();
      else {
        const btn = pop.querySelector(`button[aria-label="${delta < 0 ? 'Previous month' : 'Next month'}"]`);
        if (btn) btn.focus();
      }
    }

    function onGridKey(e) {
      const d = new Date(focusDate);
      switch (e.key) {
        case 'ArrowRight': d.setDate(d.getDate() + 1); break;
        case 'ArrowLeft': d.setDate(d.getDate() - 1); break;
        case 'ArrowDown': d.setDate(d.getDate() + 7); break;
        case 'ArrowUp': d.setDate(d.getDate() - 7); break;
        case 'Home': d.setDate(d.getDate() - d.getDay()); break;
        case 'End': d.setDate(d.getDate() + (6 - d.getDay())); break;
        case 'PageDown': e.preventDefault(); moveMonth(1, true); return;
        case 'PageUp': e.preventDefault(); moveMonth(-1, true); return;
        case 'Enter': case ' ': e.preventDefault(); commit(focusDate); return;
        default: return;
      }
      e.preventDefault();
      setFocusDate(d);
    }

    function openApg() {
      if (pop) return;
      pop = document.createElement('div');
      pop.className = 'calendar';
      pop.setAttribute('role', 'dialog');
      pop.setAttribute('aria-modal', 'true');
      pop.setAttribute('aria-label', 'Choose date');
      focusDate = picked || new Date(view.getFullYear(), view.getMonth(), 1);
      view = new Date(focusDate.getFullYear(), focusDate.getMonth(), 1);
      pop.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') { e.preventDefault(); close(true); return; }
        if (e.key === 'Tab') {
          const items = Array.from(pop.querySelectorAll('button, td[tabindex="0"]'));
          const i = items.indexOf(document.activeElement);
          if (e.shiftKey && i <= 0) { e.preventDefault(); items[items.length - 1].focus(); }
          else if (!e.shiftKey && i === items.length - 1) { e.preventDefault(); items[0].focus(); }
        }
      });
      renderApg();
      (opts.button || input).parentElement.append(pop);
      if (opts.button) opts.button.setAttribute('aria-expanded', 'true');
      focusCell();
    }

    if (opts.mode === 'apg') {
      opts.button.setAttribute('aria-haspopup', 'dialog');
      opts.button.setAttribute('aria-expanded', 'false');
      opts.button.addEventListener('click', () => (pop ? close(true) : openApg()));
      input.addEventListener('change', () => { picked = parseUS(input.value) || picked; });
    } else {
      if (opts.openOn === 'focus') input.addEventListener('focus', openPointer);
      input.addEventListener('click', openPointer);
      document.addEventListener('click', (e) => { if (pop && !pop.contains(e.target) && e.target !== input) close(false); });
      if (opts.revertTypedOnBlur) {
        // Defect: the widget only trusts dates picked in its calendar and overwrites typed text on blur.
        input.addEventListener('blur', () => { input.value = picked ? us(picked) : ''; close(false); });
      }
    }
    return { close };
  }

  /* ------------------------------------------------------------------ combobox (autocomplete list) */
  function combobox(opts) {
    const input = opts.input;
    const items = opts.options;
    const list = document.createElement('ul');
    list.className = 'listbox';
    list.id = input.id + '-list';
    list.hidden = true;
    input.parentElement.append(list);
    input.setAttribute('autocomplete', 'off');
    let active = -1;
    let shown = [];

    function render() {
      const q = input.value.trim().toLowerCase();
      shown = items.filter((t) => t.toLowerCase().includes(q));
      list.innerHTML = '';
      shown.forEach((t, i) => {
        const li = document.createElement('li');
        li.textContent = t;
        li.id = `${list.id}-${i}`;
        if (opts.mode === 'apg') { li.setAttribute('role', 'option'); li.setAttribute('aria-selected', String(i === active)); }
        if (i === active) li.classList.add('active');
        li.addEventListener('mousedown', (e) => e.preventDefault());
        li.addEventListener('click', () => choose(t));
        list.append(li);
      });
      list.hidden = shown.length === 0;
      if (opts.mode === 'apg') {
        input.setAttribute('aria-expanded', String(!list.hidden));
        if (active >= 0 && shown[active]) input.setAttribute('aria-activedescendant', `${list.id}-${active}`);
        else input.removeAttribute('aria-activedescendant');
      }
    }

    function choose(t) {
      input.value = t;
      input.dataset.selected = t;
      active = -1;
      list.hidden = true;
      if (opts.mode === 'apg') { input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); }
      if (opts.onSelect) opts.onSelect(t);
    }

    input.addEventListener('input', () => { delete input.dataset.selected; active = -1; render(); });
    if (opts.mode === 'apg') {
      input.setAttribute('role', 'combobox');
      input.setAttribute('aria-autocomplete', 'list');
      input.setAttribute('aria-expanded', 'false');
      input.setAttribute('aria-controls', list.id);
      list.setAttribute('role', 'listbox');
      if (opts.label) list.setAttribute('aria-label', opts.label);
      input.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) { active = 0; render(); } else { active = Math.min(active + 1, shown.length - 1); render(); } }
        else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(active - 1, 0); render(); }
        else if (e.key === 'Enter' && !list.hidden && active >= 0) { e.preventDefault(); choose(shown[active]); }
        else if (e.key === 'Escape') { active = -1; list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); }
      });
      input.addEventListener('blur', () => { list.hidden = true; input.setAttribute('aria-expanded', 'false'); });
    } else {
      document.addEventListener('click', (e) => { if (e.target !== input && !list.contains(e.target)) list.hidden = true; });
    }
    return { choose };
  }

  window.Widgets = { datePicker, combobox, parseUS, us, MONTHS };
})();
