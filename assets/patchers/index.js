// Home page patcher — overrides static template counters from window.HUB_DATA.
// Injected at build time before </body>.
(function () {
  if (!window.HUB_DATA) return;
  const s = window.HUB_DATA.stats || {}, c = window.HUB_DATA.client || {};
  const projects = window.HUB_DATA.projects || [];
  const activeProjects = projects.filter(p => p.status === 'active' && !p.isPM).length;

  function setCounter(label, val, unit) {
    document.querySelectorAll('.lbl, .stat-label').forEach(el => {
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

  setCounter('hours · mtd', s.hoursMonthToDate ?? 0, '/ ' + (s.hoursBudget ?? 0) + ' hrs');
  setCounter('tasks completed · mtd', s.tasksCompletedMTD ?? 0);
  setCounter('tasks completed · qtd', s.tasksCompletedQTD ?? 0);
  setCounter('projects completed · all-time', s.projectsCompletedAllTime ?? 0);
  setCounter('velocity · tasks per week', s.avgWeeklyVelocity ?? 0, '6wk avg');
  setCounter('active projects', activeProjects);
  setCounter('weekly velocity', s.avgWeeklyVelocity ?? 0, 'tasks / wk');

  document.querySelectorAll('.hero-briefing .cell').forEach(cell => {
    const lbl = cell.querySelector('.lbl');
    if (!lbl) return;
    const txt = lbl.textContent.trim().toLowerCase();
    const sub = cell.querySelector('.sub');
    const fill = cell.querySelector('.util .fill');
    const budget = s.hoursBudget || 1, hours = s.hoursMonthToDate || 0;
    const pct = Math.round(100 * hours / budget);
    if (txt.startsWith('hours')) {
      if (sub) sub.textContent = pct + '% used · current month';
      if (fill) fill.style.width = Math.min(100, pct) + '%';
    }
    if (txt.startsWith('tasks completed · mtd') && sub) {
      const pc = new Set((window.HUB_DATA.tasksCompletedRecent || []).map(t => t.project)).size;
      sub.textContent = 'Across ' + (pc || activeProjects) + ' projects';
    }
    if (txt.startsWith('tasks completed · qtd') && sub) sub.textContent = c.quarter || '';
    if (txt.startsWith('projects completed') && sub) sub.textContent = (s.projectsCompletedAllTime || 0) + ' delivered';
    if (txt.startsWith('velocity') && sub) sub.textContent = '6-wk rolling';
  });

  document.querySelectorAll('.pulse-stats .stat').forEach(stat => {
    const lbl = stat.querySelector('.stat-label');
    const sub = stat.querySelector('.stat-sub');
    if (!lbl || !sub) return;
    const txt = lbl.textContent.trim().toLowerCase();
    const budget = s.hoursBudget || 1, hours = s.hoursMonthToDate || 0;
    const pct = Math.round(100 * hours / budget);
    if (txt.startsWith('hours')) sub.textContent = pct + '% used · ' + (pct > 100 ? 'over budget' : 'on pace');
    if (txt.startsWith('tasks completed')) {
      const pc = new Set((window.HUB_DATA.tasksCompletedRecent || []).map(t => t.project)).size;
      sub.textContent = 'Across ' + (pc || activeProjects) + ' projects';
    }
    if (txt.startsWith('active projects')) sub.textContent = activeProjects + ' in flight';
    if (txt.startsWith('weekly velocity')) sub.textContent = '6-wk rolling avg';
  });

  const sub = document.querySelector('.hero-sub');
  if (sub) {
    sub.innerHTML = sub.innerHTML.replace(
      /<span[^>]*>[^<]*active projects<\/span>/i,
      '<span style="color: var(--ls-lime); font-weight: 500;">' + activeProjects + ' active project' + (activeProjects === 1 ? '' : 's') + '</span>'
    );
  }
  const meta = document.querySelector('.hero-meta-row span');
  if (meta && c.asOf) {
    const d = new Date(c.asOf + 'T12:00:00');
    meta.textContent = d.toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric', year: 'numeric' });
  }
  const appsCount = (window.HUB_DATA.apps || []).length;
  document.querySelectorAll('.apps-head .btn').forEach(btn => {
    btn.textContent = 'See all ' + appsCount + ' →';
  });
})();

// Hide the home apps section if no curated apps yet.
(function () {
  const apps = (window.HUB_DATA && window.HUB_DATA.apps) || [];
  if (apps.length > 0) return;
  document.querySelectorAll('.apps-head').forEach(el => el.style.display = 'none');
  const grid = document.getElementById('apps-A');
  if (grid) grid.style.display = 'none';
})();
