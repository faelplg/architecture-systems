// Progressive enhancement only. Every page is complete without this script.
(() => {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  // Side index: mark the section currently in view.
  const indexLinks = [...document.querySelectorAll('.side a[href^="#"]')];
  const targets = indexLinks.map(link => document.getElementById(decodeURIComponent(link.hash.slice(1)))).filter(Boolean);
  if (targets.length && 'IntersectionObserver' in window) {
    const visible = new Set();
    const update = () => {
      // The last section in reading order that reaches the top band is the one being read.
      const current = targets.filter(target => visible.has(target)).at(-1);
      for (const link of indexLinks) {
        if (current && link.hash === `#${current.id}`) link.setAttribute('aria-current', 'true');
        else link.removeAttribute('aria-current');
      }
    };
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) visible.add(entry.target); else visible.delete(entry.target);
      }
      update();
    }, { rootMargin: '0px 0px -60% 0px' });
    targets.forEach(target => observer.observe(target));
  }

  // Plates: optional zoom to half of the export's natural width.
  for (const button of document.querySelectorAll('button[data-zoom]')) {
    const plate = document.getElementById(button.getAttribute('aria-controls'));
    const image = plate?.querySelector('img');
    if (!plate || !image) continue;
    button.hidden = false;
    plate.style.setProperty('--zoom-width', `${Math.round(Number(image.getAttribute('width')) / 2)}px`);
    button.addEventListener('click', () => {
      const on = button.getAttribute('aria-pressed') !== 'true';
      button.setAttribute('aria-pressed', String(on));
      plate.classList.toggle('zoomed', on);
    });
  }

  // Use-case flows: Previous / Next and Left / Right arrow keys, only while
  // focus is inside that flow. No auto-play.
  for (const flow of document.querySelectorAll('[data-flow]')) {
    const steps = [...flow.querySelectorAll('ol.steps > li')];
    const controls = flow.querySelector('.flow-controls');
    const previous = flow.querySelector('[data-step="previous"]');
    const next = flow.querySelector('[data-step="next"]');
    const status = flow.querySelector('.flow-status');
    if (!steps.length || !controls) continue;
    controls.hidden = false;
    let index = -1;
    const show = value => {
      index = Math.max(0, Math.min(steps.length - 1, value));
      steps.forEach((step, position) => {
        if (position === index) step.setAttribute('aria-current', 'step');
        else step.removeAttribute('aria-current');
      });
      // aria-disabled, not disabled, so focus stays on the control at either end.
      previous.setAttribute('aria-disabled', String(index === 0));
      next.setAttribute('aria-disabled', String(index === steps.length - 1));
      status.textContent = `Step ${index + 1} of ${steps.length}`;
      steps[index].scrollIntoView({ block: 'nearest', behavior: reduced.matches ? 'auto' : 'smooth' });
    };
    previous.addEventListener('click', () => show(index - 1));
    next.addEventListener('click', () => show(index + 1));
    flow.addEventListener('keydown', event => {
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      if (event.key === 'ArrowRight') { show(index + 1); event.preventDefault(); }
      if (event.key === 'ArrowLeft') { show(index - 1); event.preventDefault(); }
    });
  }
})();
