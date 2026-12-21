// График строится по данным сценария, которые шаблон передал в data-атрибутах canvas.
for (const canvas of document.querySelectorAll('.break-chart')) {
  const ctx = canvas.getContext('2d');
  let progress = 0;
  let pointerX = null;

  const draw = () => {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width) return;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = rect.width * ratio;
    canvas.height = 250 * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    const w = rect.width, h = 250, pad = { l: 48, r: 16, t: 18, b: 34 };
    const p = Number(canvas.dataset.price), v = Number(canvas.dataset.variable), f = Number(canvas.dataset.fixed), plan = Number(canvas.dataset.plan);
    const bep = Number(canvas.dataset.bep) || 0;
    const maxQ = Math.max(plan * 1.15, bep * 1.2, 10);
    const maxY = Math.max(p * maxQ, v * maxQ + f, 1) * 1.08;
    const plotWidth = w - pad.l - pad.r, plotHeight = h - pad.t - pad.b;
    const X = q => pad.l + q / maxQ * plotWidth;
    const Y = money => h - pad.b - money / maxY * plotHeight;

    ctx.clearRect(0, 0, w, h);
    ctx.font = '11px system-ui';
    ctx.fillStyle = '#8690a2';
    ctx.strokeStyle = '#e9edf4';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const y = pad.t + i * plotHeight / 4;
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
      ctx.fillText(`${Math.round(maxY * (1 - i / 4) / 1000)}k`, 5, y + 4);
    }

    const line = (fn, color, width = 3) => {
      const count = Math.max(1, Math.round(64 * progress));
      ctx.beginPath();
      for (let i = 0; i <= count; i++) {
        const q = maxQ * i / 64, x = X(q), y = Y(fn(q));
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
      ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = 'round'; ctx.stroke();
    };

    line(q => p * q, '#6158e8', 3.2);
    line(q => v * q + f, '#e7a14a', 2.8);
    if (bep > 0) {
      const bx = X(bep);
      ctx.setLineDash([5, 5]); ctx.strokeStyle = '#8f94a4'; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(bx, pad.t); ctx.lineTo(bx, h - pad.b); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = '#737b8f'; ctx.fillText('порог', Math.min(bx + 5, w - 45), pad.t + 11);
    }

    if (pointerX !== null) {
      const q = Math.max(0, Math.min(maxQ, (pointerX - pad.l) / plotWidth * maxQ));
      const revenue = p * q, cost = v * q + f;
      ctx.strokeStyle = '#a9afbd'; ctx.setLineDash([3, 4]); ctx.beginPath();
      ctx.moveTo(X(q), pad.t); ctx.lineTo(X(q), h - pad.b); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = '#fff'; ctx.strokeStyle = '#dce1ea'; ctx.lineWidth = 1;
      const boxW = 168, boxH = 48, boxX = Math.max(4, Math.min(w - boxW - 4, X(q) + 10));
      const boxY = pad.t + 7;
      ctx.beginPath(); ctx.roundRect(boxX, boxY, boxW, boxH, 8); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#344158'; ctx.font = '10px system-ui';
      ctx.fillText(`${Math.round(q)} шт.`, boxX + 9, boxY + 16);
      ctx.fillStyle = '#6158e8'; ctx.fillText(`Выручка: ${Math.round(revenue).toLocaleString('ru-RU')} ₽`, boxX + 9, boxY + 30);
      ctx.fillStyle = '#bd812b'; ctx.fillText(`Затраты: ${Math.round(cost).toLocaleString('ru-RU')} ₽`, boxX + 9, boxY + 43);
    }

    ctx.fillStyle = '#8690a2'; ctx.font = '11px system-ui';
    ctx.fillText('0', pad.l - 3, h - 9);
    ctx.fillText(`${Math.round(maxQ)} шт.`, w - 55, h - 9);
  };

  const animate = () => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reducedMotion) { progress = 1; draw(); return; }
    const start = performance.now();
    const frame = now => {
      progress = Math.min(1, (now - start) / 650);
      draw();
      if (progress < 1) requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  };

  canvas.addEventListener('pointermove', event => {
    pointerX = event.offsetX;
    draw();
  });
  canvas.addEventListener('pointerleave', () => { pointerX = null; draw(); });
  animate();
  new ResizeObserver(() => { progress = 1; draw(); }).observe(canvas);
}
