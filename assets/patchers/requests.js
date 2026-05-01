// Requests page patcher — hydrate project dropdown from HUB_DATA.projects.
(function () {
  const sel = document.getElementById('projectSelect');
  if (!sel || !window.HUB_DATA) return;
  const projects = (window.HUB_DATA.projects || []).filter(p => !p.isPM && p.status !== 'complete');
  const otherOpt = sel.querySelector('option:last-child');
  projects.forEach(p => {
    const opt = document.createElement('option');
    opt.value = p.name; opt.textContent = p.name;
    sel.insertBefore(opt, otherOpt);
  });
})();
