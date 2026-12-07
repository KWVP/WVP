/* Touchscreen signature pad (finger / stylus / mouse).
 * SignPad.open(title) -> Promise<string|null> : trimmed PNG data URL, or null if cancelled. */
(function () {
  const css = `
  #sp-modal{position:fixed;inset:0;background:rgba(20,30,45,.55);display:none;z-index:50;align-items:center;justify-content:center;padding:12px}
  #sp-modal.open{display:flex}
  #sp-modal .sp-card{background:#fff;border-radius:14px;width:min(900px,100%);padding:14px;display:flex;flex-direction:column;gap:10px;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  #sp-modal h3{margin:0;color:#0B5DA7;font-size:17px}
  #sp-modal .sp-wrap{position:relative}
  #sp-modal .sp-wrap::after{content:"";position:absolute;left:6%;right:6%;bottom:28%;border-bottom:1px solid #D6DCE3;pointer-events:none}
  #sp-modal canvas{width:100%;height:min(50vh,340px);border:2px solid #C9D2DC;border-radius:10px;background:#fff;touch-action:none;display:block;cursor:crosshair}
  #sp-modal .sp-btns{display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap}
  #sp-modal button{font:inherit;font-size:16px;font-weight:600;border-radius:9px;padding:12px 18px;border:1px solid #0B5DA7;background:#fff;color:#0B5DA7;cursor:pointer;min-height:48px}
  #sp-modal button.sp-primary{background:#0B5DA7;color:#fff}
  #sp-modal .sp-msg{color:#b42318;font-size:14px;min-height:18px}`;
  const style = document.createElement("style"); style.textContent = css; document.head.append(style);
  const modal = document.createElement("div");
  modal.id = "sp-modal"; modal.setAttribute("role", "dialog"); modal.setAttribute("aria-modal", "true");
  modal.innerHTML = `<div class="sp-card"><h3 class="sp-title">Signature</h3>
    <div class="sp-wrap"><canvas></canvas></div><div class="sp-msg"></div>
    <div class="sp-btns"><button class="sp-erase">Erase</button><button class="sp-cancel">Cancel</button>
    <button class="sp-ok sp-primary">Validate</button></div></div>`;
  document.addEventListener("DOMContentLoaded", () => document.body.append(modal));
  if (document.body) document.body.append(modal);

  const canvas = modal.querySelector("canvas"), ctx = canvas.getContext("2d"), msg = modal.querySelector(".sp-msg");
  let drawing = false, last = null, strokes = 0, box = null, resolver = null;

  function reset() {
    const r = canvas.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(r.width * dpr); canvas.height = Math.round(r.height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = ctx.fillStyle = "#0a1f44";
    ctx.clearRect(0, 0, r.width, r.height); strokes = 0; box = null; msg.textContent = "";
  }
  const pos = (e) => { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const grow = (p) => { box = box ? { x0: Math.min(box.x0, p.x), y0: Math.min(box.y0, p.y), x1: Math.max(box.x1, p.x), y1: Math.max(box.y1, p.y) }
                                  : { x0: p.x, y0: p.y, x1: p.x, y1: p.y }; };
  canvas.addEventListener("pointerdown", (e) => {
    e.preventDefault(); canvas.setPointerCapture(e.pointerId);
    drawing = true; last = pos(e); grow(last); strokes++; msg.textContent = "";
    ctx.beginPath(); ctx.arc(last.x, last.y, 1.3, 0, Math.PI * 2); ctx.fill();
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!drawing) return; e.preventDefault();
    for (const ev of (e.getCoalescedEvents ? e.getCoalescedEvents() : [e])) {
      const p = pos(ev);
      ctx.lineWidth = ev.pointerType === "pen" && ev.pressure > 0 ? 1.2 + ev.pressure * 2.6 : 2.6;
      ctx.beginPath(); ctx.moveTo(last.x, last.y);
      ctx.quadraticCurveTo(last.x, last.y, (last.x + p.x) / 2, (last.y + p.y) / 2); ctx.lineTo(p.x, p.y); ctx.stroke();
      last = p; grow(p);
    }
  });
  const stop = () => { drawing = false; };
  canvas.addEventListener("pointerup", stop); canvas.addEventListener("pointercancel", stop);

  function close(value) { modal.classList.remove("open"); const r = resolver; resolver = null; if (r) r(value); }
  modal.querySelector(".sp-erase").onclick = reset;
  modal.querySelector(".sp-cancel").onclick = () => close(null);
  modal.querySelector(".sp-ok").onclick = () => {
    if (!strokes || !box) { msg.textContent = "Please sign in the box first."; return; }
    const dpr = window.devicePixelRatio || 1, m = 6;
    const sx = Math.max(0, (box.x0 - m) * dpr), sy = Math.max(0, (box.y0 - m) * dpr);
    const sw = Math.min(canvas.width - sx, (box.x1 - box.x0 + 2 * m) * dpr);
    const sh = Math.min(canvas.height - sy, (box.y1 - box.y0 + 2 * m) * dpr);
    const out = document.createElement("canvas"); out.width = Math.ceil(sw); out.height = Math.ceil(sh);
    out.getContext("2d").drawImage(canvas, sx, sy, sw, sh, 0, 0, sw, sh);
    close(out.toDataURL("image/png"));
  };
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && modal.classList.contains("open")) close(null); });

  window.SignPad = {
    open(title) {
      if (!modal.isConnected) document.body.append(modal);
      modal.querySelector(".sp-title").textContent = title || "Signature";
      modal.classList.add("open"); reset();
      return new Promise((res) => (resolver = res));
    },
  };
})();
