// Projects page patcher — fixes the static template stat counters.
(function () {
  if (!window.HUB_DATA) return;
  const s = window.HUB_DATA.stats || {};
  const projects = window.HUB_DATA.projects || [];
  const activeNonPm = projects.filter(p => p.status === 'active' && !p.isPM).length;

  function setCounter(label, val, unit) {
    document.querySelectorAll('.stat-label').forEach(el => {
      const txt = el.textContent.trim().toLowerCase();
      if (txt.startsWith(label.toLowerCase())) {
        const cell = el.parentElement;
        const counter = cell.querySelector('[data-counter]');
        if (counter) { counter.setAttribute('data-counter', val); counter.textContent = val; }
        if (unit !== undefined) {
          const unitEl = cell.querySelector('.unit');
          if (unitEl) unitEl.textContent = unit;
        }
      }
    });
  }
  setCounter('active projects', activeNonPm);
  setCounter('open tasks', s.tasksActive ?? 0);
  setCounter('waiting on you', s.tasksWaitingOnYou ?? 0);
  setCounter('completed', s.tasksCompletedMTD ?? 0);
})();
