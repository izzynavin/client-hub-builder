/* Shared nav + page-level utilities. No framework, no build step. */

// Inject topbar into [data-topbar] placeholder.
// Supports pages at root (./index.html) and subpages (./pages/*.html).
async function injectTopbar(activeKey) {
  const slot = document.querySelector('[data-topbar]');
  if (!slot) return;

  // Calculate base path based on location depth.
  const path = location.pathname.replace(/\/$/, '');
  const inSub = /\/(pages|apps)\//.test(path);
  const base = inSub ? '..' : '.';

  try {
    const res = await fetch(`${base}/shared/topbar.html`);
    let html = await res.text();

    // Rewrite relative links & image sources to match current depth.
    html = html.replace(/href="\.\/(.*?)"/g, (m, p1) => `href="${base}/${p1}"`);
    html = html.replace(/src="\.\/(.*?)"/g, (m, p1) => `src="${base}/${p1}"`);

    slot.innerHTML = html;

    // Mark active nav item.
    if (activeKey) {
      const active = slot.querySelector(`[data-nav="${activeKey}"]`);
      if (active) active.classList.add('active');
    }

    // Render any icons that came in with the topbar.
    if (window.lucide && typeof window.lucide.createIcons === 'function') {
      window.lucide.createIcons();
    }
  } catch (err) {
    console.warn('Topbar inject failed:', err);
    // Fallback: render minimal topbar.
    slot.innerHTML = `<header class="topbar"><div class="topbar-inner"><div class="brand-lockup"><a href="${base}/index.html" class="brand-logo"><span class="dot">LS</span><span>Client Hub</span></a></div></div></header>`;
  }
}

// Smooth scroll for anchor links.
document.addEventListener('click', (e) => {
  const a = e.target.closest('a[href^="#"]');
  if (!a) return;
  const id = a.getAttribute('href').slice(1);
  const el = document.getElementById(id);
  if (el) { e.preventDefault(); el.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
});

// Stat counters — animate from 0 to target when in view.
function animateCounters() {
  const els = document.querySelectorAll('[data-counter]');
  if (!('IntersectionObserver' in window)) {
    els.forEach(el => { el.textContent = el.dataset.counter; });
    return;
  }
  const obs = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      const el = e.target;
      const target = parseFloat(el.dataset.counter);
      const suffix = el.dataset.suffix || '';
      const prefix = el.dataset.prefix || '';
      const duration = 1200;
      const start = performance.now();
      const startVal = 0;
      function tick(now) {
        const p = Math.min(1, (now - start) / duration);
        const eased = 1 - Math.pow(1 - p, 3);
        const val = startVal + (target - startVal) * eased;
        const isInt = Number.isInteger(target);
        el.textContent = prefix + (isInt ? Math.round(val).toLocaleString() : val.toFixed(1)) + suffix;
        if (p < 1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
      obs.unobserve(el);
    });
  }, { threshold: 0.2 });
  els.forEach(el => obs.observe(el));
}

// Render Lucide icons after any dynamic HTML insertion.
function renderIcons() {
  if (window.lucide && typeof window.lucide.createIcons === 'function') {
    window.lucide.createIcons();
  }
}
// Run on DOM ready.
window.addEventListener('DOMContentLoaded', () => {
  animateCounters();
  renderIcons();
});
// Also run after injectTopbar completes and after any page script runs.
window.addEventListener('load', renderIcons);
