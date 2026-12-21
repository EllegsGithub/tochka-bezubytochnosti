// Небольшой canvas-график без сторонних библиотек. Шкала всегда включает плановый объём.
for (const canvas of document.querySelectorAll('.break-chart')) {
  const draw = () => {
    const rect = canvas.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    canvas.width = rect.width * ratio; canvas.height = 220 * ratio;
    const ctx = canvas.getContext('2d'); ctx.scale(ratio, ratio);
    const w = rect.width, h = 220, pad = {l: 42, r: 12, t: 12, b: 30};
    const p = Number(canvas.dataset.price), v = Number(canvas.dataset.variable), f = Number(canvas.dataset.fixed), plan = Number(canvas.dataset.plan);
    const maxQ = Math.max(plan * 1.15, Number(canvas.dataset.bep) * 1.2 || 10, 10);
    const maxY = Math.max(p * maxQ, v * maxQ + f, 1) * 1.08;
    const X = q => pad.l + q / maxQ * (w - pad.l - pad.r), Y = money => h - pad.b - money / maxY * (h - pad.t - pad.b);
    ctx.font = '11px system-ui'; ctx.fillStyle = '#878b96'; ctx.strokeStyle = '#ececf0'; ctx.lineWidth = 1;
    for (let i=0;i<=4;i++) { const y=pad.t+i*(h-pad.t-pad.b)/4; ctx.beginPath();ctx.moveTo(pad.l,y);ctx.lineTo(w-pad.r,y);ctx.stroke();ctx.fillText(Math.round(maxY*(1-i/4)/1000)+'k',3,y+4); }
    const line = (fn,color) => {ctx.beginPath();for(let i=0;i<=60;i++){const q=maxQ*i/60;const x=X(q),y=Y(fn(q));i?ctx.lineTo(x,y):ctx.moveTo(x,y);}ctx.strokeStyle=color;ctx.lineWidth=2.5;ctx.stroke();};
    line(q=>p*q,'#5552e8'); line(q=>v*q+f,'#e7a14a');
    if (canvas.dataset.bep) { const bx=X(Number(canvas.dataset.bep)); ctx.setLineDash([4,4]);ctx.strokeStyle='#9c9aae';ctx.beginPath();ctx.moveTo(bx,pad.t);ctx.lineTo(bx,h-pad.b);ctx.stroke();ctx.setLineDash([]); }
    ctx.fillStyle='#858894';ctx.fillText('0',pad.l-3,h-8);ctx.fillText(Math.round(maxQ)+' шт.',w-48,h-8);
  };
  draw(); new ResizeObserver(draw).observe(canvas);
}
