/* Export product photos on their site backdrop using the reviewed contours.
   No background inference: equipment pixels come directly from the source image. */
(() => {
  'use strict';
  if (window.__pelcomPhotoExport) return;
  window.__pelcomPhotoExport = true;
  const states = new WeakMap();
  const cache = new Map();
  const limit = 64;
  const original = img => img.currentSrc || img.src;
  function points(clip, width, height) {
    if (!clip.startsWith('polygon(')) return null;
    const coords = clip.slice(8, -1).replace(/^(?:nonzero|evenodd),\s*/, '').split(',');
    const result = coords.map(pair => pair.trim().split(/\s+/).map((v, i) => {
      if (/^-?[\d.]+%$/.test(v)) return parseFloat(v) * (i ? height : width) / 100;
      if (/^-?[\d.]+px$/.test(v) || v === '0') return parseFloat(v);
      return NaN;
    }));
    return result.length >= 3 && result.every(p => p.length === 2 && p.every(Number.isFinite)) ? result : null;
  }
  const equipment = '.pelcom-equipment-theme .pelcom-content img,.hero-media img,.product-card img,.medical-photo,.rugged-hero-image';
  function backdrop(img, clipped) {
    // A clipped image's own background is clipped too; use its surrounding tile.
    for (let node = clipped ? img.parentElement : img; node; node = node.parentElement) {
      const color = getComputedStyle(node).backgroundColor;
      if (/^rgb\(/.test(color) || /^rgba\([^)]*,\s*1\)$/.test(color)) return color;
    }
    return 'rgb(243, 248, 253)';
  }
  function complexBackdrop(img) {
    for (let node=img; node; node=node.parentElement) {
      const style=getComputedStyle(node);
      if (style.backgroundImage !== 'none') return true;
      for (const pseudo of ['::before','::after']) {
        const layer=getComputedStyle(node,pseudo);
        if (layer.content !== 'none' && layer.content !== 'normal' && layer.backgroundImage !== 'none') return true;
      }
      if (/^rgb\(/.test(style.backgroundColor) || /^rgba\([^)]*,\s*1\)$/.test(style.backgroundColor)) return false;
    }
    return false;
  }
  function trimCache() {
    if (cache.size <= limit) return;
    const used = new Set(Array.from(document.images, n => n.currentSrc || n.src));
    for (const img of document.images) if (img.srcset.startsWith('blob:')) used.add(img.srcset);
    for (const [key, entry] of cache) {
      if (cache.size <= limit) break;
      if (entry.url && !used.has(entry.url)) {
        URL.revokeObjectURL(entry.url);
        cache.delete(key);
      }
    }
  }
  async function convert(img) {
    if (!(img instanceof HTMLImageElement) || !img.src || img.src.startsWith('blob:') || img.src.startsWith('data:')) return;
    let state = states.get(img);
    if (!state) { state = { token: 0 }; states.set(img, state); }
    if (state.url && img.srcset === state.url) {
      if (img.src === state.requestSrc) return;
      // A color/360 controller selected another source. Restore its selection
      // first; the new original's load event will generate its own PNG.
      const previousSrcset = state.srcset;
      if (state.mask) {
        for (const [name, value, priority] of state.mask) value ? img.style.setProperty(name, value, priority) : img.style.removeProperty(name);
        state.mask = null;
      }
      state.url = null; ++state.token;
      if (previousSrcset) img.srcset = previousSrcset;
      else img.removeAttribute('srcset');
      return;
    }
    if (!img.complete || !img.naturalWidth) return;
    const source = original(img);
    const requestSrc = img.src;
    if (source.startsWith('blob:') || new URL(source, location.href).origin !== location.origin) return;
    const clip = getComputedStyle(img).clipPath;
    const polygon = points(clip, img.naturalWidth, img.naturalHeight);
    if (!polygon && (!img.matches(equipment) || /\.svg(?:[?#]|$)/i.test(source))) return;
    const background = backdrop(img, Boolean(polygon));
    const token = ++state.token;
    const key = source + '\n' + clip + '\n' + background;
    try {
      let entry = cache.get(key);
      if (!entry) {
        entry = {};
        entry.ready = new Promise((resolve, reject) => {
          const canvas = document.createElement('canvas');
          canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
          const ctx = canvas.getContext('2d');
          ctx.fillStyle = background; ctx.fillRect(0, 0, canvas.width, canvas.height);
          if (polygon) {
            ctx.beginPath(); polygon.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
            ctx.closePath(); ctx.clip(clip.includes('evenodd') ? 'evenodd' : 'nonzero');
          }
          ctx.drawImage(img, 0, 0);
          if (!polygon) {
            const alpha = document.createElement('canvas'); alpha.width=canvas.width; alpha.height=canvas.height;
            const ac=alpha.getContext('2d'); ac.drawImage(img,0,0);
            const rgba=ac.getImageData(0,0,alpha.width,alpha.height).data;
            entry.hasAlpha=false;
            for (let i=3;i<rgba.length;i+=4) if (rgba[i]<255) { entry.hasAlpha=true; break; }
          }
          canvas.toBlob(blob => {
            if (!blob) { reject(new Error('PNG encoding failed')); return; }
            entry.url = URL.createObjectURL(blob); resolve(entry.url);
          }, 'image/png');
        });
        cache.set(key, entry);
      }
      const url = await entry.ready;
      if (state.token !== token || original(img) !== source || img.src !== requestSrc) return;
      // A detached decoder prevents a flash while switching to the same-sized PNG with the backdrop.
      const decoded = new Image(); decoded.src = url; await decoded.decode();
      if (state.token !== token || original(img) !== source || img.src !== requestSrc) return;
      img.dataset.exportPhotoSource = source;
      img.dataset.exportPhotoClip = clip;
      img.dataset.exportPhotoBackground = background;
      // Preserve src and all source-specific CSS, including responsive size
      // limits. currentSrc becomes the PNG used by the browser's Save Image.
      if (entry.hasAlpha && complexBackdrop(img)) {
        const properties=['mask-image','mask-size','mask-position','mask-repeat','mask-mode'];
        state.mask=properties.map(name=>[name,img.style.getPropertyValue(name),img.style.getPropertyPriority(name)]);
        const fit=getComputedStyle(img).objectFit;
        img.style.setProperty('mask-image', 'url('+JSON.stringify(source)+')', 'important');
        img.style.setProperty('mask-size', ['contain','cover'].includes(fit) ? fit : '100% 100%', 'important');
        img.style.setProperty('mask-position', getComputedStyle(img).objectPosition, 'important');
        img.style.setProperty('mask-repeat','no-repeat','important');
        img.style.setProperty('mask-mode','alpha','important');
      }
      state.requestSrc = requestSrc;
      state.srcset = img.getAttribute('srcset') || '';
      state.url = url;
      img.srcset = url;
      trimCache();
    } catch (error) {
      cache.delete(key);
      // Leave the original reviewed image and its CSS mask intact on failure.
      console.warn('Pelcom product photo export:', source, error);
    }
  }
  document.addEventListener('load', event => { if (event.target instanceof HTMLImageElement) convert(event.target); }, true);
  new MutationObserver(records => {
    for (const record of records) {
      if (record.type === 'attributes') convert(record.target);
      else for (const node of record.addedNodes) {
        if (node instanceof HTMLImageElement) convert(node);
        else if (node instanceof Element) node.querySelectorAll('img').forEach(convert);
      }
    }
  }).observe(document.documentElement, { subtree: true, childList: true, attributes: true, attributeFilter: ['src', 'srcset'] });
  // 360° still drags via its parent; right-click must target the actual PNG.
  const style = document.createElement('style');
  style.textContent = '.hero-media .spin360-img{pointer-events:auto!important}';
  document.head.append(style);
  document.addEventListener('pointerdown', event => {
    const spin = event.target.closest?.('.spin360');
    if (event.button === 2 && spin && spin.hasPointerCapture(event.pointerId)) spin.releasePointerCapture(event.pointerId);
  });
  document.querySelectorAll('img').forEach(convert);
})();
