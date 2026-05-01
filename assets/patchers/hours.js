// Hours page patcher — fixes the static template counters + engagement-start eyebrow.
(function () {
  if (!window.HUB_DATA) return;
  const s = window.HUB_DATA.stats || {}, c = window.HUB_DATA.client || {};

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
  function setSub(label, sub) {
    document.querySelectorAll('.stat-label').forEach(el => {
      const txt = el.textContent.trim().toLowerCase();
      if (txt.startsWith(label.toLowerCase())) {
        const subEl = el.parentElement.querySelector('.stat-sub');
        if (subEl) subEl.textContent = sub;
      }
    });
  }

  const budget = s.hoursBudget || 0, mtd = s.hoursMonthToDate ?? 0;
  const qtd = s.hoursQuarterToDate ?? 0, all = s.hoursAllTime ?? 0, avg = s.hoursAvgPerMonth ?? 0;
  const pct = budget > 0 ? Math.round(100 * mtd / budget) : 0;

  setCounter('this month', mtd, '/ ' + budget + ' hrs');
  setSub('this month', pct + '% used · ' + (pct > 100 ? 'over budget' : 'on pace'));
  setCounter('quarter to date', qtd, 'hrs');
  setSub('quarter to date', (c.quarter || '') + ' to date');
  setCounter('since engagement start', all, 'hrs');
  if (c.engagementStart) {
    const d = new Date(c.engagementStart + 'T12:00:00');
    setSub('since engagement start',
      d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) + ' — today');
  }
  setCounter('avg per month', avg, 'hrs');
  setSub('avg per month', (avg <= budget ? 'Under' : 'Over') + ' ' + budget + 'hr budget');

  const eyebrow = document.querySelector('.page-title-block .eyebrow');
  if (eyebrow && c.engagementStart) {
    const d = new Date(c.engagementStart + 'T12:00:00');
    eyebrow.textContent = 'Engagement hours · since ' +
      d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  }
})();
