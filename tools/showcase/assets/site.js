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

  // Side index: a disclosure that is open without JS. Closed at 900px and
  // below, open (summary hidden by CSS, list sticky) from 901px.
  const narrowIndex = window.matchMedia('(max-width: 900px)');
  const syncIndex = () => {
    for (const details of document.querySelectorAll('details.side-nav')) details.open = !narrowIndex.matches;
  };
  syncIndex();
  narrowIndex.addEventListener('change', syncIndex);

  // Plates: Fit, 50% and 100% of the export's natural width. When zoomed, the
  // frame scrolls to the diagram content box computed at build time.
  const zoomGroups = [];
  for (const group of document.querySelectorAll('[data-zoom-group]')) {
    const plate = document.getElementById(group.dataset.plate);
    const image = plate?.querySelector('img');
    if (!image) continue;
    const buttons = [...group.querySelectorAll('button[data-zoom]')];
    const natural = Number(image.getAttribute('width'));
    const box = {
      x: Number(image.dataset.contentX), y: Number(image.dataset.contentY),
      width: Number(image.dataset.contentWidth), height: Number(image.dataset.contentHeight),
    };
    const state = { mode: 'fit' };
    const recentre = () => {
      if (state.mode === 'fit') return;
      const target = window.showcaseZoom.scrollTarget({
        box,
        scale: image.getBoundingClientRect().width / natural,
        offset: { x: image.offsetLeft, y: image.offsetTop },
        frame: { width: plate.clientWidth, height: plate.clientHeight },
        max: { left: plate.scrollWidth - plate.clientWidth, top: plate.scrollHeight - plate.clientHeight },
      });
      plate.scrollLeft = target.left;
      plate.scrollTop = target.top;
    };
    const apply = mode => {
      state.mode = mode;
      for (const button of buttons) {
        const current = button.dataset.zoom === mode;
        button.setAttribute('aria-pressed', String(current));
        button.textContent = current ? `${button.dataset.label} (current)` : button.dataset.label;
      }
      if (mode === 'fit') {
        plate.classList.remove('zoomed');
        plate.style.removeProperty('--zoom-width');
        plate.scrollLeft = 0;
        plate.scrollTop = 0;
      } else {
        plate.style.setProperty('--zoom-width', `${window.showcaseZoom.zoomWidth(mode, natural)}px`);
        plate.classList.add('zoomed');
        recentre();
      }
    };
    for (const button of buttons) button.addEventListener('click', () => apply(button.dataset.zoom));
    zoomGroups.push(recentre);
  }
  let resizeFrame = 0;
  window.addEventListener('resize', () => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(() => zoomGroups.forEach(recentre => recentre()));
  });

  // Below 768px the text alternative is the primary reading path: move it
  // above the zoom row and the plate, in DOM (so tab and reading order) too.
  const narrowPlate = window.matchMedia('(max-width: 767px)');
  const syncPlates = () => {
    for (const block of document.querySelectorAll('.plate-block')) {
      const alt = block.querySelector(':scope > .alt');
      const tools = block.querySelector(':scope > .plate-tools');
      const plate = block.querySelector(':scope > .plate');
      if (!alt || !tools || !plate) continue;
      if (narrowPlate.matches) block.insertBefore(alt, tools);
      else plate.after(alt);
    }
  };
  syncPlates();
  narrowPlate.addEventListener('change', syncPlates);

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
