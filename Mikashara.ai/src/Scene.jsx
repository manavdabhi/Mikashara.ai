import React, { useEffect, useRef } from 'react';

// Layer fine, translucent filaments into a moving sheet of light.
function paintWave(ctx, width, height, time, drift) {
  ctx.clearRect(0, 0, width, height);
  ctx.globalCompositeOperation = 'lighter';
  for (const side of [-1, 1]) {
    ctx.save();
    if (side === 1) {
      ctx.translate(width, 0);
      ctx.scale(-1, 1);
    }
    const span = width * .53;
    const sway = Math.sin(time * .58 + side) * .045 + drift * .055;
    for (let i = 0; i < 175; i++) {
      const f = i / 174;
      const ripple = Math.sin(f * 5 + time * .64 + side);
      const start = height * (.22 + f * .66 + sway + side * .08);
      const crest = height * (.91 - f * .3 + .09 * ripple);
      const end = height * (.58 + f * .09 + sway);
      const glow = ctx.createLinearGradient(0, 0, span, 0);
      const color = f < .37 ? '125,64,250' : f < .77 ? '188,71,244' : '255,94,125';
      const alpha = .12 + .31 * Math.pow(Math.cos(f * 13 + time * .37), 8);
      glow.addColorStop(0, 'rgba(' + color + ',' + alpha + ')');
      glow.addColorStop(.42, 'rgba(' + color + ',' + alpha * .64 + ')');
      glow.addColorStop(.94, 'rgba(110,40,190,0)');
      ctx.strokeStyle = glow;
      ctx.lineWidth = 1.25;
      ctx.beginPath();
      ctx.moveTo(-12, start);
      ctx.bezierCurveTo(span * (.26 + f * .12), crest + height * .19,
        span * .55, crest - height * (.04 + f * .19), span, end);
      ctx.stroke();
    }
    ctx.restore();
  }
}

function paintOrb(ctx, t, drift, working) {
  ctx.clearRect(0, 0, 320, 320);
  ctx.save();
  ctx.translate(160, 160);
  ctx.rotate(-.6 + Math.sin(t * .7) * .23 + drift * .45);
  const aura = ctx.createRadialGradient(0, 0, 5, 0, 0, 144);
  aura.addColorStop(0, '#13062a');
  aura.addColorStop(.65, '#390988');
  aura.addColorStop(.86, '#9a4bff55');
  aura.addColorStop(1, '#a348ff00');
  ctx.fillStyle = aura;
  ctx.fillRect(-160,-160,320,320);
  ctx.globalCompositeOperation = 'lighter';
  const shades = ['#ff8358','#ff52a7','#903aff','#627dff','#ce95ff','#ffb98b'];
  for (let band = 0; band < 6; band++) {
    const phase = t * .83 + band * 1.047;
    ctx.rotate(Math.PI / 3);
    for (let i = 0; i < 65; i++) {
      const f = i / 64;
      const angle = f * 2.2 + phase;
      const radius = 114 + 7 * Math.sin(angle * 2) + 4 * Math.cos(phase);
      const fold = Math.cos(angle) * 86;
      ctx.globalAlpha = .067 + .2 * Math.pow(f, 5);
      ctx.lineWidth = .65 + .45 * f;
      ctx.strokeStyle = shades[band];
      ctx.beginPath();
      ctx.moveTo(-radius, 0);
      ctx.bezierCurveTo(-radius, -radius * 1.27, fold, -radius * 1.12, radius, 0);
      ctx.bezierCurveTo(radius * .5, 28 + fold, -radius * .65, -fold * 1.3, -radius, 0);
      ctx.stroke();
    }
  }
  ctx.restore();
  if (working) {
    ctx.beginPath();
    ctx.arc(160,160,141,t*3,t*3+2.4);
    ctx.strokeStyle = '#ffcfed';
    ctx.lineWidth = 2;
    ctx.stroke();
  }
}

export default function Scene({ orb = false, working = false, paused }) {
  const canvas = useRef(null);
  useEffect(() => {
    const el = canvas.current;
    const ctx = el.getContext('2d');
    let frame, last = 0, time = 1, drift = 0, target = 0;
    const reduce = matchMedia('(prefers-reduced-motion: reduce)');
    function draw() {
      if (orb) paintOrb(ctx, time, drift, working);
      else paintWave(ctx, el.width, el.height, time, drift);
    }
    function resize() {
      const ratio = Math.min(window.devicePixelRatio, 1.5);
      el.width = orb ? 640 : Math.round(el.clientWidth * ratio);
      el.height = orb ? 640 : Math.round(el.clientHeight * ratio);
      if (orb) ctx.scale(2,2);
      draw();
    }
    function tick(now) {
      frame = requestAnimationFrame(tick);
      if (now - last < (orb ? 32 : 48)) return;
      time += Math.min(80, now - last) * (working ? .002 : .001);
      last = now;
      drift += (target - drift) * .09;
      draw();
    }
    function start() {
      cancelAnimationFrame(frame);
      if (!paused && !reduce.matches && !document.hidden) frame = requestAnimationFrame(tick);
    }
    function move(e) { target = e.clientX / window.innerWidth * 2 - 1; }
    const observer = new ResizeObserver(resize);
    observer.observe(el);
    window.addEventListener('pointermove', move);
    document.addEventListener('visibilitychange', start);
    reduce.addEventListener('change', start);
    start();
    return () => {
      observer.disconnect();
      cancelAnimationFrame(frame);
      window.removeEventListener('pointermove', move);
      document.removeEventListener('visibilitychange', start);
      reduce.removeEventListener('change', start);
    };
  }, [orb, working, paused]);
  return <canvas aria-hidden="true" className={orb ? 'orb' : 'ribbons'} ref={canvas}/>;
}
