# ==============================================================================
# GITHUB CODESPACES ULTRA-FAST VIRAL "CLAUDE CODE" 1080p YOUTUBE VIDEO MAKER
# 20-25 Min FULL 100% Material • 10 Real German Voices • Real Hinglish Coach
# Uses 4 Parallel Chromium Workers + Smart Keyframe Engine
# ==============================================================================
import os, re, json, base64, glob, math, hashlib, asyncio, subprocess, time
import numpy as np
import edge_tts
from pydub import AudioSegment
from playwright.async_api import async_playwright

T0 = time.time()

# ===================== SETTINGS =====================
HINGLISH_VOICE  = "hi-IN-MadhurNeural" # Male: hi-IN-MadhurNeural | Female: hi-IN-SwaraNeural
HINGLISH_RATE   = "+8%"                # Crisp, energetic YouTube pacing
ENABLE_BGM      = True                 # Subtle warm ambient pad underneath
WORKERS         = 4                    # Parallel Chromium workers
# ====================================================

def norm_text(t):
    return re.sub(r"\s+", " ", t.replace("[||]", ",").replace("|", ",")).strip()

def extract_js_array(js_code, var_name):
    m = re.search(rf'const\s+{var_name}\s*=\s*\[', js_code)
    if not m: return []
    start = m.end() - 1
    depth, in_str, esc, end = 0, None, False, start
    for i in range(start, len(js_code)):
        ch = js_code[i]
        if in_str:
            if esc: esc = False
            elif ch == '\\': esc = True
            elif ch == in_str: in_str = None
        else:
            if ch in ("'", '"', '`'): in_str = ch
            elif ch == '[': depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0: end = i + 1; break
    raw = js_code[start:end]
    out, i, in_str, esc = [], 0, None, False
    while i < len(raw):
        ch = raw[i]
        if in_str:
            out.append(ch)
            if esc: esc = False
            elif ch == '\\': esc = True
            elif ch == in_str: in_str = None
            i += 1
        else:
            if ch in ("'", '"'): in_str = ch; out.append(ch); i += 1
            elif ch == '/' and i + 1 < len(raw) and raw[i+1] == '/':
                nl = raw.find('\n', i); i = len(raw) if nl == -1 else nl
            else: out.append(ch); i += 1
    raw = ''.join(out)
    res, i = [], 0
    while i < len(raw):
        ch = raw[i]
        if ch == "'":
            res.append('"'); i += 1
            while i < len(raw):
                c = raw[i]
                if c == '\\' and i + 1 < len(raw):
                    nxt = raw[i+1]
                    if nxt == "'": res.append("'")
                    elif nxt == '"': res.append('\\"')
                    else: res.append('\\' + nxt)
                    i += 2
                elif c == '"': res.append('\\"'); i += 1
                elif c == "'": res.append('"'); i += 1; break
                else: res.append(c); i += 1
        elif ch == '"':
            res.append('"'); i += 1
            while i < len(raw):
                c = raw[i]; res.append(c)
                if c == '\\' and i + 1 < len(raw): res.append(raw[i+1]); i += 2
                elif c == '"': i += 1; break
                else: i += 1
        else: res.append(ch); i += 1
    s = ''.join(res)
    s = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)(\s*:)', r'\1"\2"\3', s)
    s = re.sub(r':\s*\+(\d+)', r': \1', s)
    s = re.sub(r',\s*([}\]])', r'\1', s)
    return json.loads(s)

VOICE_LABELS = {
    "Kore": "Hannah • Native DE", "Aoede": "Sophie • Native DE", "Fenrir": "Lukas • Native DE",
    "Charon": "Jonas • Native DE", "Puck": "Max • Native DE", "Leda": "Mia • Native DE",
    "Orus": "Tim • Native DE", "Zephyr": "Lena • Native DE", "Autonoe": "Frau Klein • Native DE",
    "Callirrhoe": "Jan • Native DE",
}
EDGE_DE_POOL = [
    ("de-DE-ConradNeural", "Conrad • Native DE"), ("de-DE-KatjaNeural", "Katja • Native DE"),
    ("de-DE-KillianNeural", "Killian • Native DE"), ("de-DE-AmalaNeural", "Amala • Native DE"),
    ("de-DE-FlorianMultilingualNeural", "Florian • Native DE"), ("de-DE-SeraphinaMultilingualNeural", "Seraphina • Native DE"),
]
CHAR_TO_VOICE = {
    "Lukas": "Fenrir", "Anna": "Kore", "Mama": "Aoede", "Kollege": "Puck",
    "Nachbarin": "Autonoe", "Angehörige": "Leda", "Interviewer": "Charon", "Du": "Callirrhoe"
}

def load_norm_audio(path, target_dbfs=-14.5):
    seg = AudioSegment.from_file(path).set_frame_rate(44100).set_channels(2)
    if seg.dBFS != float("-inf"):
        seg = seg.apply_gain(target_dbfs - seg.dBFS)
    return seg

def make_sfx(kind, sr=44100):
    if kind == "pop":
        t = np.linspace(0, 0.08, int(sr*0.08), False)
        w = np.sin(2*np.pi*np.cumsum(np.linspace(340, 720, len(t)))/sr) * np.exp(-t*38) * 0.22
    elif kind == "whoosh":
        t = np.linspace(0, 0.28, int(sr*0.28), False)
        w = np.convolve(np.random.randn(len(t)), np.ones(18)/18.0, mode="same") * (np.sin(np.pi*t/0.28)**2) * 0.16
    elif kind == "chime":
        t = np.linspace(0, 0.35, int(sr*0.35), False)
        w = (0.55*np.sin(2*np.pi*880*t) + 0.45*np.sin(2*np.pi*1318.5*t)) * np.exp(-t*9.5) * 0.18
    elif kind == "tick":
        w = np.zeros(int(sr*2.5))
        for sec in [0.0, 0.8, 1.6]:
            st = int(sec*sr); tt = np.linspace(0, 0.045, int(sr*0.045), False)
            w[st:st+len(tt)] += np.sin(2*np.pi*1050*tt) * np.exp(-tt*70) * 0.18
    else: return None
    pcm = (np.clip(w, -1.0, 1.0)*32767).astype(np.int16)
    return AudioSegment(np.column_stack((pcm, pcm)).tobytes(), frame_rate=sr, sample_width=2, channels=2)

STAGE_HTML = r"""<!DOCTYPE html>
<html lang="de"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&family=JetBrains+Mono:wght@600;800&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { width: 1920px; height: 1080px; overflow: hidden; font-family: 'Inter', system-ui, sans-serif; background: #040711; color: #f8fafc; position: relative; }
  .orb { position: absolute; border-radius: 9999px; filter: blur(130px); opacity: 0.34; pointer-events: none; }
  .orb-1 { width: 760px; height: 760px; background: #10b981; top: -180px; left: -120px; }
  .orb-2 { width: 720px; height: 720px; background: #0ea5e9; bottom: -220px; right: -120px; }
  .orb-3 { width: 520px; height: 520px; background: #8b5cf6; top: 300px; left: 760px; opacity: 0.16; }
  .grid-bg { position: absolute; inset: 0; background-image: radial-gradient(rgba(255,255,255,0.075) 1.2px, transparent 1.2px); background-size: 40px 40px; pointer-events: none; }
  .prog-track { position: absolute; top: 0; left: 0; right: 0; height: 6px; background: rgba(255,255,255,0.06); z-index: 30; }
  .prog-fill { height: 100%; background: linear-gradient(90deg, #10b981, #38bdf8, #a78bfa); box-shadow: 0 0 18px #34d399; width: 0%; }
  .topbar { position: absolute; top: 6px; left: 0; right: 0; height: 76px; background: rgba(8, 13, 25, 0.78); backdrop-filter: blur(20px); border-bottom: 1px solid rgba(255,255,255,0.08); display: flex; align-items: center; justify-content: space-between; padding: 0 44px; z-index: 20; }
  .dots { display: flex; gap: 10px; align-items: center; }
  .dot { width: 14px; height: 14px; border-radius: 50%; }
  .d-r { background: #ff5f56; } .d-y { background: #ffbd2e; } .d-g { background: #27c93f; }
  .term-path { font-family: 'JetBrains Mono', monospace; font-size: 20px; color: #94a3b8; margin-left: 18px; }
  .term-path b { color: #e2e8f0; }
  .chap-pill { font-family: 'JetBrains Mono', monospace; font-size: 20px; font-weight: 800; padding: 10px 24px; border-radius: 999px; background: rgba(16,185,129,0.14); border: 1.5px solid rgba(52,211,153,0.45); color: #6ee7b7; box-shadow: 0 0 24px rgba(16,185,129,0.18); }
  #stage { position: absolute; top: 82px; bottom: 132px; left: 0; right: 0; padding: 36px 56px; display: flex; align-items: center; justify-content: center; z-index: 10; }
  .glass { background: rgba(15, 23, 42, 0.74); backdrop-filter: blur(24px); border: 1.5px solid rgba(255,255,255,0.10); border-radius: 30px; box-shadow: 0 28px 80px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.08); }
  .pause-pill { display: inline-block; margin: 0 8px; padding: 2px 10px; border-radius: 8px; background: rgba(52,211,153,0.18); color: #6ee7b7; font-family: 'JetBrains Mono', monospace; font-size: 0.78em; font-weight: 800; vertical-align: middle; }
  .mono { font-family: 'JetBrains Mono', monospace; }
  .dock { position: absolute; bottom: 0; left: 0; right: 0; height: 132px; background: rgba(7, 11, 22, 0.88); backdrop-filter: blur(24px); border-top: 1px solid rgba(255,255,255,0.09); display: flex; align-items: center; gap: 28px; padding: 0 44px; z-index: 20; }
  .spk-badge { min-width: 340px; padding: 14px 24px; border-radius: 20px; font-size: 22px; font-weight: 800; display: flex; align-items: center; gap: 14px; border: 1.5px solid rgba(52,211,153,0.5); background: rgba(16,185,129,0.14); color: #a7f3d0; }
  .spk-badge.coach { border-color: rgba(56,189,248,0.55); background: rgba(14,165,233,0.14); color: #bae6fd; }
  .spk-badge.countdown { border-color: rgba(251,191,36,0.7); background: rgba(245,158,11,0.18); color: #fde047; }
  .spk-dot { width: 12px; height: 12px; border-radius: 50%; background: currentColor; box-shadow: 0 0 12px currentColor; }
  .wave { display: flex; align-items: center; gap: 6px; height: 64px; min-width: 196px; }
  .wbar { width: 6px; border-radius: 99px; background: #34d399; height: 10px; }
  .karaoke { flex: 1; font-size: 30px; font-weight: 700; line-height: 1.35; color: #64748b; overflow: hidden; }
  .karaoke .w-done { color: #cbd5e1; }
  .karaoke .w-now { color: #ffffff; text-shadow: 0 0 22px rgba(52,211,153,0.85); background: rgba(52,211,153,0.16); padding: 2px 8px; border-radius: 8px; }
</style></head><body>
  <div class="orb orb-1" id="orb1"></div><div class="orb orb-2" id="orb2"></div><div class="orb orb-3" id="orb3"></div>
  <div class="grid-bg"></div>
  <div class="prog-track"><div class="prog-fill" id="prog"></div></div>
  <div class="topbar">
    <div style="display:flex;align-items:center;">
      <div class="dots"><div class="dot d-r"></div><div class="dot d-y"></div><div class="dot d-g"></div></div>
      <div class="term-path">~/german-masterclass/<b>topic-02-native-fluency.tsx</b></div>
    </div>
    <div class="chap-pill" id="chap">00 • INTRO</div>
  </div>
  <div id="stage"></div>
  <div class="dock">
    <div class="spk-badge" id="spk"><div class="spk-dot"></div><span id="spk-txt">COACH</span></div>
    <div class="wave" id="wave"></div>
    <div class="karaoke" id="cap"></div>
  </div>
<script>
  const waveEl = document.getElementById('wave');
  for (let i=0; i<18; i++) { const b = document.createElement('div'); b.className='wbar'; waveEl.appendChild(b); }
  const bars = Array.from(document.querySelectorAll('.wbar'));
  const fmtDE = s => (s||'').replace(/\[\|\|\]/g, '<span class="pause-pill">||</span>');
  const esc = s => (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  const fmtDEsafe = s => fmtDE(esc(s));
  let lastSegId = -1;

  window.renderFrame = function(segId, seg, localT, gProg, amp, fIdx) {
    document.getElementById('orb1').style.transform = `translate(${Math.sin(fIdx*0.09)*40}px, ${Math.cos(fIdx*0.07)*30}px)`;
    document.getElementById('orb2').style.transform = `translate(${Math.cos(fIdx*0.08)*45}px, ${Math.sin(fIdx*0.09)*30}px)`;
    document.getElementById('prog').style.width = (gProg * 100).toFixed(2) + '%';
    document.getElementById('chap').textContent = seg.chapter;
    const spk = document.getElementById('spk');
    spk.className = 'spk-badge ' + seg.speaker_type;
    document.getElementById('spk-txt').textContent = seg.speaker_label;
    const barCol = seg.speaker_type==='german' ? '#34d399' : (seg.speaker_type==='countdown' ? '#fbbf24' : '#38bdf8');
    bars.forEach((b, i) => {
      const ph = Math.sin(fIdx * 1.15 + i * 0.65) * 0.5 + 0.5;
      b.style.height = Math.max(8, Math.min(62, 8 + amp * 54 * (0.4 + 0.6 * ph))) + 'px';
      b.style.background = barCol;
    });

    const words = (seg.caption || '').split(/\s+/).filter(Boolean);
    const progW = Math.min(0.999, localT / Math.max(0.25, seg.duration - 0.18));
    const curW = Math.floor(progW * words.length);
    const startW = Math.max(0, curW - 10);
    document.getElementById('cap').innerHTML = words.slice(startW, startW + 16).map((w, idx) => {
      const gi = startW + idx;
      if (gi < curW) return `<span class="w-done">${esc(w)}</span>`;
      if (gi === curW) return `<span class="w-now">${esc(w)}</span>`;
      return `<span>${esc(w)}</span>`;
    }).join(' ');

    const ease = 1 - Math.pow(1 - Math.min(1, localT / 0.28), 3);
    const yIn = ((1 - ease) * 34).toFixed(1), scIn = (0.965 + 0.035 * ease).toFixed(4);
    const p = seg.payload, stg = document.getElementById('stage');

    if (lastSegId !== segId || seg.layout === 'reflex') {
      lastSegId = segId;
      let html = '';
      if (seg.layout === 'title') {
        html = `<div class="glass" id="card-main" style="width:1480px;padding:86px 76px;text-align:center;border-color:${p.accent}66;box-shadow:0 30px 90px rgba(0,0,0,0.6),0 0 60px ${p.accent}22;">
          <div class="mono" style="display:inline-block;padding:12px 30px;border-radius:999px;font-size:24px;font-weight:800;color:${p.accent};background:${p.accent}18;border:1.5px solid ${p.accent}66;margin-bottom:34px;">${esc(p.act)}</div>
          <div style="font-size:84px;font-weight:900;letter-spacing:-2px;line-height:1.1;background:linear-gradient(135deg,#ffffff 30%,${p.accent} 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:32px;">${esc(p.title)}</div>
          <div style="width:240px;height:6px;border-radius:99px;background:${p.accent};margin:0 auto 36px;box-shadow:0 0 24px ${p.accent};"></div>
          <div style="font-size:34px;font-weight:600;color:#cbd5e1;line-height:1.45;">${esc(p.sub)}</div>
        </div>`;
      } else if (seg.layout === 'whatsapp') {
        const incGlow = p.stage==='incoming' ? 'border:2px solid #34d399;box-shadow:0 0 36px rgba(52,211,153,0.28);' : 'border:1px solid rgba(255,255,255,0.08);';
        const tbDim = (p.stage==='intro'||p.stage==='incoming') ? 'opacity:0.4;' : 'border-color:#fb7185;box-shadow:0 0 30px rgba(251,113,133,0.18);';
        const nvOn = (p.stage==='compare'||p.stage==='native');
        html = `<div id="card-main" style="display:grid;grid-template-columns:1fr 1fr;gap:36px;width:100%;height:100%;">
          <div class="glass" style="background:#0b141a;display:flex;flex-direction:column;overflow:hidden;">
            <div style="background:#18252d;padding:22px 32px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(255,255,255,0.07);">
              <div style="font-size:28px;font-weight:800;">💬 ${esc(p.char)} <span style="font-size:18px;color:#34d399;font-weight:600;margin-left:10px;">• online</span></div>
              <div class="mono" style="font-size:20px;color:#6ee7b7;">${p.idx} / ${p.total}</div>
            </div>
            <div style="padding:30px;display:flex;flex-direction:column;gap:22px;flex:1;">
              <div style="background:#1f2c34;padding:26px 28px;border-radius:0 22px 22px 22px;${incGlow}">
                <div class="mono" style="font-size:18px;color:#6ee7b7;margin-bottom:12px;">🎙️ VOICE NOTE • ${esc(p.time)} • ${esc(p.pillar)}</div>
                <div style="font-size:32px;font-weight:700;line-height:1.45;">${fmtDEsafe(p.incoming)}</div>
              </div>
              <div style="background:rgba(14,165,233,0.12);border:1.5px solid rgba(56,189,248,0.4);padding:18px 24px;border-radius:18px;">
                <div class="mono" style="font-size:16px;color:#38bdf8;margin-bottom:6px;">SITUATION CUE</div>
                <div style="font-size:24px;color:#e2e8f0;font-weight:600;">${esc(p.cue)}</div>
              </div>
              ${p.stage==='native' ? `<div style="background:#005c4b;padding:24px 28px;border-radius:22px 0 22px 22px;margin-left:44px;border:2px solid #34d399;box-shadow:0 0 36px rgba(52,211,153,0.3);">
                <div class="mono" style="font-size:17px;color:#a7f3d0;margin-bottom:8px;">✓✓ YOU • ULTRA-NATIVE REPLY</div>
                <div style="font-size:28px;font-weight:700;line-height:1.4;">${fmtDEsafe(p.nv.text)}</div>
              </div>` : ''}
            </div>
          </div>
          <div class="glass" style="padding:34px;display:flex;flex-direction:column;gap:26px;">
            <div class="mono" style="font-size:20px;color:#94a3b8;letter-spacing:1.5px;">⚡ RESPONSE BREAKDOWN</div>
            <div style="background:rgba(244,63,94,0.09);border:1.5px solid rgba(251,113,133,0.35);border-radius:22px;padding:24px 28px;${tbDim}">
              <div class="mono" style="font-size:18px;color:#fb7185;margin-bottom:10px;">❌ TEXTBOOK (ROBOTIC) — AVOID</div>
              <div style="font-size:24px;color:#fecdd3;text-decoration:line-through;opacity:0.9;margin-bottom:12px;">${esc(p.tb.text)}</div>
              <div style="font-size:21px;color:#fda4af;">${esc(p.tb.feedback)}</div>
            </div>
            <div style="flex:1;background:${nvOn?'rgba(16,185,129,0.14)':'rgba(255,255,255,0.03)'};border:2px solid ${nvOn?'#34d399':'rgba(255,255,255,0.08)'};border-radius:24px;padding:28px 30px;${nvOn?'box-shadow:0 0 40px rgba(16,185,129,0.22);':''}">
              <div class="mono" style="font-size:19px;color:#34d399;margin-bottom:14px;">✅ ULTRA-NATIVE GERMAN (USE THIS!)</div>
              ${nvOn ? `<div style="font-size:34px;font-weight:800;line-height:1.4;color:#ffffff;margin-bottom:18px;">${fmtDEsafe(p.nv.text)}</div>
                        <div style="font-size:23px;color:#a7f3d0;line-height:1.45;">${esc(p.nv.feedback)}</div>`
                     : `<div style="font-size:28px;color:#64748b;margin-top:40px;">Listening to incoming voice note...</div>`}
            </div>
          </div>
        </div>`;
      } else if (seg.layout === 'reflex') {
        const rem = Math.max(0, 1 - localT / Math.max(0.1, seg.duration));
        const dash = (rem * 339.29).toFixed(1);
        html = `<div class="glass" id="card-main" style="width:1580px;padding:54px 64px;border-color:${p.stage==='reveal'?'#34d399':'#38bdf8'}88;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:28px;">
            <div class="mono" style="font-size:22px;color:#38bdf8;">⚡ REFLEX DRILL ${String(p.idx).padStart(2,'0')} / ${String(p.total).padStart(2,'0')}</div>
            <div class="mono" style="padding:8px 20px;border-radius:999px;background:rgba(56,189,248,0.15);color:#7dd3fc;font-size:20px;">${esc(p.tag.toUpperCase())}</div>
          </div>
          <div style="background:rgba(30,41,59,0.75);border:1.5px solid rgba(148,163,184,0.22);border-radius:24px;padding:34px 40px;margin-bottom:36px;">
            <div class="mono" style="font-size:18px;color:#94a3b8;margin-bottom:12px;">HOW DO YOU SAY THIS IN REAL GERMAN?</div>
            <div style="font-size:48px;font-weight:800;color:#fef08a;line-height:1.3;">${esc(p.cue)}</div>
          </div>
          ${p.stage==='countdown' ? `<div style="display:flex;align-items:center;justify-content:center;gap:42px;padding:24px;">
            <svg width="130" height="130" viewBox="0 0 130 130">
              <circle cx="65" cy="65" r="54" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="12"/>
              <circle cx="65" cy="65" r="54" fill="none" stroke="#fbbf24" stroke-width="12" stroke-linecap="round"
                      stroke-dasharray="339.29" stroke-dashoffset="${(339.29 - parseFloat(dash)).toFixed(1)}" transform="rotate(-90 65 65)"/>
              <text x="65" y="77" text-anchor="middle" fill="#fde047" font-family="JetBrains Mono" font-size="38" font-weight="800">${Math.ceil(rem*3)}</text>
            </svg>
            <div style="font-size:46px;font-weight:900;color:#fbbf24;">SPEAK OUT LOUD NOW!</div>
          </div>` : p.stage==='reveal' ? `<div style="background:rgba(16,185,129,0.16);border:2px solid #34d399;border-radius:26px;padding:42px 46px;box-shadow:0 0 50px rgba(16,185,129,0.25);">
            <div class="mono" style="font-size:20px;color:#6ee7b7;margin-bottom:16px;">✅ NATIVE ANSWER (${esc(p.char.toUpperCase())}) • FOLLOW || PAUSES</div>
            <div style="font-size:56px;font-weight:900;color:#ffffff;line-height:1.32;">${fmtDEsafe(p.de)}</div>
          </div>` : `<div style="text-align:center;font-size:36px;color:#64748b;padding:56px;">Get ready to speak...</div>`}
        </div>`;
      } else if (seg.layout === 'party') {
        html = `<div id="card-main" style="width:1620px;display:flex;flex-direction:column;gap:24px;">
          <div class="glass" style="padding:26px 38px;border-color:#fbbf2466;">
            <div style="display:flex;justify-content:space-between;margin-bottom:14px;">
              <div class="mono" style="font-size:22px;color:#fbbf24;">🎉 STEP ${p.idx}/${p.total} • ${esc(p.scene)}</div>
              <div class="mono" style="font-size:22px;color:#34d399;">PARTY MOOD: ${p.mood}%</div>
            </div>
            <div style="height:18px;background:rgba(255,255,255,0.08);border-radius:99px;overflow:hidden;">
              <div style="height:100%;width:${p.mood}%;background:linear-gradient(90deg,#f59e0b,#34d399);border-radius:99px;box-shadow:0 0 20px #34d399;"></div>
            </div>
          </div>
          <div class="glass" style="padding:32px 40px;border-color:${p.stage==='prompt'?'#38bdf8':'rgba(255,255,255,0.1)'};">
            <div class="mono" style="font-size:19px;color:#38bdf8;margin-bottom:12px;">${esc(p.char.toUpperCase())} SAYS:</div>
            <div style="font-size:40px;font-weight:800;line-height:1.38;">${fmtDEsafe(p.prompt)}</div>
          </div>
          ${['choice','reply','reaction'].includes(p.stage) ? `<div class="glass" style="padding:30px 40px;background:rgba(16,185,129,0.15);border-color:#34d399;">
            <div class="mono" style="font-size:19px;color:#6ee7b7;margin-bottom:10px;">🔥 ULTRA-NATIVE REPLY (+${p.best.mood||10} MOOD)</div>
            <div style="font-size:36px;font-weight:800;line-height:1.38;color:#fff;">${fmtDEsafe(p.best.text)}</div>
          </div>` : ''}
          ${p.stage==='reaction' && p.best.reaction ? `<div class="glass" style="padding:24px 38px;background:rgba(245,158,11,0.12);border-color:#fbbf24;">
            <div class="mono" style="font-size:18px;color:#fbbf24;margin-bottom:8px;">✨ ${esc(p.char.toUpperCase())} REACTS:</div>
            <div style="font-size:30px;font-weight:700;color:#fef3c7;">${esc(p.best.reaction)}</div>
          </div>` : ''}
        </div>`;
      } else if (seg.layout === 'roleplay') {
        const rows = p.turns.map((t, i) => {
          if (p.active >= 0 && i > p.active) return '';
          const isCur = (i === p.active), isDu = (t.speaker === 'Du');
          return `<div class="glass" style="padding:22px 30px;margin-${isDu?'left':'right'}:140px;background:${isDu?'rgba(16,185,129,0.16)':'rgba(30,41,59,0.75)'};border-color:${isCur?'#34d399':'rgba(255,255,255,0.1)'};${isCur?'box-shadow:0 0 36px rgba(52,211,153,0.22);transform:scale(1.015);':'opacity:0.72;'}">
            <div class="mono" style="font-size:18px;color:${isDu?'#6ee7b7':'#7dd3fc'};margin-bottom:8px;">${esc(t.speaker.toUpperCase())} • ${esc(t.cue)}</div>
            <div style="font-size:30px;font-weight:700;line-height:1.38;">${fmtDEsafe(t.de)}</div>
          </div>`;
        }).join('');
        html = `<div id="card-main" style="width:1660px;display:flex;flex-direction:column;gap:18px;">
          <div class="glass" style="padding:22px 34px;display:flex;justify-content:space-between;align-items:center;border-color:#34d39966;">
            <div style="font-size:32px;font-weight:800;">🎭 ROLEPLAY ${p.rp_idx}/${p.total}: ${esc(p.title)}</div>
            <div class="mono" style="font-size:20px;color:#34d399;">${esc(p.tag.toUpperCase())}</div>
          </div>${rows}
        </div>`;
      } else if (seg.layout === 'monologue') {
        const rows = p.lines.map((ln, i) => {
          const isCur = (i === p.active);
          return `<div class="glass" style="padding:20px 32px;background:${isCur?'rgba(16,185,129,0.18)':'rgba(15,23,42,0.6)'};border-color:${isCur?'#34d399':'rgba(255,255,255,0.07)'};${isCur?'box-shadow:0 0 40px rgba(52,211,153,0.24);transform:scale(1.02);':'opacity:0.5;'}">
            <div class="mono" style="font-size:17px;color:${isCur?'#6ee7b7':'#64748b'};margin-bottom:6px;">0${i+1} • ${esc((ln.cue||'').toUpperCase())}</div>
            <div style="font-size:30px;font-weight:${isCur?800:600};line-height:1.38;color:${isCur?'#fff':'#94a3b8'};">${fmtDEsafe(ln.de)}</div>
          </div>`;
        }).join('');
        html = `<div id="card-main" style="width:1660px;display:flex;flex-direction:column;gap:14px;">
          <div class="glass" style="padding:20px 34px;border-color:#38bdf866;font-size:32px;font-weight:800;color:#bae6fd;">🎤 ${esc(p.title)}</div>
          ${rows}
        </div>`;
      } else if (seg.layout === 'trap') {
        html = `<div id="card-main" style="width:1580px;display:flex;flex-direction:column;gap:24px;">
          <div class="mono" style="font-size:24px;color:#fbbf24;">⚠️ GRAMMAR TRAP ${p.idx} / ${p.total}</div>
          <div class="glass" style="padding:32px 42px;background:rgba(244,63,94,0.12);border-color:#fb7185;">
            <div class="mono" style="font-size:20px;color:#fb7185;margin-bottom:10px;">❌ WRONG (90% LEARNERS SAY THIS)</div>
            <div style="font-size:44px;font-weight:800;color:#fecdd3;text-decoration:line-through;">${esc(p.wrong)}</div>
          </div>
          <div class="glass" style="padding:34px 42px;background:rgba(16,185,129,0.16);border-color:#34d399;box-shadow:0 0 45px rgba(16,185,129,0.22);">
            <div class="mono" style="font-size:20px;color:#34d399;margin-bottom:10px;">✅ NATIVE & CORRECT</div>
            <div style="font-size:46px;font-weight:900;color:#ffffff;">${esc(p.right)}</div>
          </div>
          <div class="glass" style="padding:28px 42px;border-color:#38bdf866;">
            <div class="mono" style="font-size:19px;color:#38bdf8;margin-bottom:8px;">💡 WHY? (RULE)</div>
            <div style="font-size:32px;font-weight:600;color:#e2e8f0;">${esc(p.why)}</div>
          </div>
        </div>`;
      } else if (seg.layout === 'vocab') {
        const acc = p.stage==='de' ? '#34d399' : '#fbbf24';
        html = `<div class="glass" id="card-main" style="width:1460px;padding:78px 68px;text-align:center;border-color:${acc}88;box-shadow:0 30px 90px rgba(0,0,0,0.6),0 0 60px ${acc}22;">
          <div class="mono" style="font-size:24px;color:#94a3b8;margin-bottom:36px;">VOCAB CHUNK • ${String(p.idx).padStart(2,'0')} / ${String(p.total).padStart(2,'0')}</div>
          <div style="font-size:88px;font-weight:900;color:#ffffff;margin-bottom:34px;letter-spacing:-2px;">${esc(p.de)}</div>
          <div style="width:220px;height:6px;border-radius:99px;background:${acc};margin:0 auto 36px;box-shadow:0 0 22px ${acc};"></div>
          <div style="font-size:56px;font-weight:800;color:#a7f3d0;">${esc(p.hi)}</div>
        </div>`;
      }
      stg.innerHTML = html;
    }
    const cm = document.getElementById('card-main');
    if (cm) cm.style.transform = `translateY(${yIn}px) scale(${scIn})`;
  };
</script></body></html>"""

async def main():
    # 1. Auto-find uploaded HTML in current folder
    html_candidates = [f for f in glob.glob("*.html") if f != "stage.html"]
    if not html_candidates:
        raise FileNotFoundError("❌ HTML file nahi mili! Apni 'Topic2_10Voice_GameStudio_Offline (1).html' file is folder mein upload karo.")
    html_path = html_candidates[0]
    print(f"📄 Found HTML: {html_path}")

    with open(html_path, "r", encoding="utf-8") as f:
        raw_html = f.read()

    os.makedirs("embedded_wavs", exist_ok=True)
    os.makedirs("tts_cache", exist_ok=True)
    os.makedirs("frames", exist_ok=True)

    m_aud = re.search(r'<script id="embedded-audio-pack" type="application/json">(.*?)</script>', raw_html, re.S)
    audio_pack = json.loads(m_aud.group(1)) if m_aud else {}
    embedded_by_text, embedded_by_key = {}, {}
    for idx, (k, data_uri) in enumerate(audio_pack.items()):
        if "base64," not in data_uri: continue
        voice_id, txt = k.split("::", 1) if "::" in k else ("Kore", k)
        out_wav = f"embedded_wavs/emb_{idx:03d}_{voice_id}.wav"
        if not os.path.exists(out_wav):
            with open(out_wav, "wb") as wf:
                wf.write(base64.b64decode(data_uri.split("base64,", 1)[1]))
        ck = norm_text(txt).lower()
        embedded_by_key[(voice_id, ck)] = (out_wav, voice_id)
        if ck not in embedded_by_text:
            embedded_by_text[ck] = (out_wav, voice_id)
    print(f"🎙️ Extracted {len(audio_pack)} REAL Neural German WAV clips (10 voices)!")

    clean_html = re.sub(r'<script id="embedded-audio-pack"[^>]*>.*?</script>', '', raw_html, flags=re.S)
    clean_html = re.sub(r'<script data-bard-client-injected="true"[^>]*>.*?</script>', '', clean_html, flags=re.S)
    scripts = re.findall(r'<script(?![^>]*src=)[^>]*>(.*?)</script>', clean_html, re.S)
    main_js = max(scripts, key=len)

    CONTENT = {
        "wa": extract_js_array(main_js, "WA_SCENARIOS"),
        "reflex": extract_js_array(main_js, "REFLEX_CARDS"),
        "party": extract_js_array(main_js, "PARTY_STEPS"),
        "roleplays": extract_js_array(main_js, "CORE_ROLEPLAYS"),
        "monoA": extract_js_array(main_js, "MONOLOGUE_A"),
        "monoB": extract_js_array(main_js, "MONOLOGUE_B"),
        "traps": extract_js_array(main_js, "GRAMMAR_TRAPS"),
        "vocab": extract_js_array(main_js, "VOCAB_BANK"),
    }
    print("📊 100% Material Extracted:", {k: len(v) for k, v in CONTENT.items()})

    # 2. Build Storyboard Specs
    SPECS = []
    def add_spec(chapter, layout, kind, text, char_or_lbl, caption, payload, sfx="none", pad_ms=240, seed=0):
        SPECS.append({
            "chapter": chapter, "layout": layout, "kind": kind, "text": text,
            "char": char_or_lbl, "caption": caption, "payload": payload,
            "sfx": sfx, "pad_ms": pad_ms, "seed": seed
        })

    add_spec("00 • INTRO", "title", "hi",
        "Agar aap Germany mein jaakar textbook wali German bolte ho, toh log turant samajh jaate hain ki aap sirf kitaab se padh ke aaye ho. "
        "Aaj ke is complete masterclass mein hum Topic 2 — Familie, Freunde aur Smalltalk — ko 100 percent real Germans ki tarah master karenge. "
        "Isme 10 alag real German voices hain, WhatsApp voice notes, 30 rapid reflex drills, WG-Party drama, 5 real-life roleplays, B2 C1 monologues, grammar traps aur 52 daily vocab chunks. Chalo shuru karte hain!",
        "COACH", "Topic 2: Familie, Freunde & Smalltalk — 100% Real Native German Masterclass",
        {"act": "TOPIC 02 // MASTERCLASS", "title": "Familie, Freunde & Smalltalk",
         "sub": "WhatsApp • 30 Reflex Drills • WG-Party • 5 Roleplays • B2/C1 Monologues • 52 Vocab", "accent": "#34d399"}, "whoosh", 350)

    wa_list = CONTENT["wa"]
    add_spec("01 • WHATSAPP", "title", "hi",
        "Act 1: WhatsApp Voice-Note Simulator. Har scenario mein pehle real German voice note suno, phir dekho textbook reply kyun robotic lagta hai aur ultra-native German kaise bolte hain.",
        "COACH", "Act 1: WhatsApp Voice-Note Simulator — Textbook vs Ultra-Native",
        {"act": "ACT 01", "title": "WhatsApp Voice-Note Simulator", "sub": f"{len(wa_list)} Real Daily Voice Notes • Native vs Textbook Breakdown", "accent": "#34d399"}, "whoosh", 280)
    for idx, sc in enumerate(wa_list, 1):
        char, cue, inc, opts = sc.get("char","Lukas"), sc.get("cue",""), sc.get("incoming",""), sc.get("options",[])
        tb = next((o for o in opts if o.get("type")=="textbook"), opts[0] if opts else {})
        nv = next((o for o in opts if o.get("type")=="native"), opts[-1] if opts else {})
        bp = {"idx": idx, "total": len(wa_list), "char": char, "pillar": sc.get("pillar","Smalltalk"), "time": sc.get("time","09:14"), "incoming": inc, "cue": cue, "tb": tb, "nv": nv}
        add_spec("01 • WHATSAPP", "whatsapp", "hi", f"Scenario {idx}. {char} ka voice note aaya hai. {cue}. Suno.", "COACH", f"Scenario {idx}/{len(wa_list)} — {char}: {cue}", {**bp, "stage": "intro"}, "pop", 180)
        add_spec("01 • WHATSAPP", "whatsapp", "de", inc, char, inc.replace("[||]", " • "), {**bp, "stage": "incoming"}, "none", 300, idx)
        add_spec("01 • WHATSAPP", "whatsapp", "hi", f"Textbook reply stiff lagega. {tb.get('feedback','')} Real German reply suno!", "COACH", f"Avoid Textbook! {tb.get('feedback','')}", {**bp, "stage": "compare"}, "pop", 160)
        add_spec("01 • WHATSAPP", "whatsapp", "de", nv.get("text",""), "Du", nv.get("text","").replace("[||]", " • "), {**bp, "stage": "native"}, "chime", 380, idx+3)

    ref_list = CONTENT["reflex"]
    add_spec("02 • REFLEX ARENA", "title", "hi",
        f"Act 2: 5-Second Reflex Arena! Ab aayenge poore {len(ref_list)} super useful daily German sentences. Hinglish cue aate hi zor se German bolna, phir real German voice answer bolegi. Ready? Let's go!",
        "COACH", f"Act 2: {len(ref_list)} Rapid-Fire Reflex Drills — Speak Before Timer Ends!",
        {"act": "ACT 02", "title": "5-Second Reflex Arena", "sub": f"{len(ref_list)} Instant Speaking Drills • Pause-Rhythm Training", "accent": "#38bdf8"}, "whoosh", 280)
    for idx, rc in enumerate(ref_list, 1):
        cue, de, tag, char = rc.get("cue",""), rc.get("de",""), rc.get("tag","Smalltalk"), rc.get("char","Lukas")
        bp = {"idx": idx, "total": len(ref_list), "tag": tag, "cue": cue, "de": de, "char": char}
        add_spec("02 • REFLEX ARENA", "reflex", "hi", f"Number {idx}. {cue.replace('⚡ RAPID:', 'Rapid fire!')}", "COACH", f"Bolne ki koshish karo: {cue}", {**bp, "stage": "prompt"}, "pop", 80)
        add_spec("02 • REFLEX ARENA", "reflex", "cd", "", "⏱️ SPEAK NOW!", "Zor se German mein bolo... 3... 2... 1...", {**bp, "stage": "countdown"}, "tick", 0)
        add_spec("02 • REFLEX ARENA", "reflex", "de", de, char, de.replace("[||]", " • "), {**bp, "stage": "reveal"}, "chime", 320, idx)

    party_list = CONTENT["party"]
    add_spec("03 • WG-PARTY", "title", "hi",
        "Act 3: German WG-Party Mini-Drama! Imagine karo aap Germany mein apni pehli house party mein pahunche ho. Dekho ultra-native reply se mood meter kaise boost hota hai!",
        "COACH", "Act 3: German WG-Party Simulator — Live Mood Meter",
        {"act": "ACT 03", "title": "WG-Party Mini-Drama", "sub": f"{len(party_list)} Interactive Party Moments • Live Mood Meter", "accent": "#fbbf24"}, "whoosh", 280)
    mood = 55
    for idx, ps in enumerate(party_list, 1):
        char, scene, prompt, choices = ps.get("char","Lukas"), ps.get("scene","WG-Party"), ps.get("prompt",""), ps.get("choices",[])
        best = choices[0] if choices else {"text":"","reaction":"","mood":10}
        new_mood = min(100, mood + int(best.get("mood", 10)))
        bp = {"idx": idx, "total": len(party_list), "char": char, "scene": scene, "prompt": prompt, "best": best}
        add_spec("03 • WG-PARTY", "party", "de", prompt, char, prompt.replace("[||]", " • "), {**bp, "mood": mood, "stage": "prompt"}, "pop", 200, idx)
        add_spec("03 • WG-PARTY", "party", "hi", "Yahan awkward mat hona! Ultra-native reply suno:", "COACH", f"Ultra-Native Reply (+{best.get('mood',10)} Mood Boost!)", {**bp, "mood": mood, "stage": "choice"}, "none", 100)
        add_spec("03 • WG-PARTY", "party", "de", best.get("text",""), "Du", best.get("text","").replace("[||]", " • "), {**bp, "mood": new_mood, "stage": "reply"}, "chime", 200, idx+5)
        if best.get("reaction"):
            add_spec("03 • WG-PARTY", "party", "de", best["reaction"], char, best["reaction"], {**bp, "mood": new_mood, "stage": "reaction"}, "none", 320, idx+7)
        mood = new_mood

    rp_list = CONTENT["roleplays"]
    add_spec("04 • ROLEPLAYS", "title", "hi",
        f"Act 4: {len(rp_list)} Real-Life Core Roleplays! Hospital ward, break room smalltalk, aur job interview ke tough sawaal — sab real native dialogue mein suno!",
        "COACH", f"Act 4: {len(rp_list)} Real-Life Roleplays (Hospital, Work, Interview)",
        {"act": "ACT 04", "title": "5 Real-Life Core Roleplays", "sub": "Hospital Empathy • Station Smalltalk • Job Interview Stress-Test", "accent": "#34d399"}, "whoosh", 280)
    for rp_idx, rp in enumerate(rp_list, 1):
        title, tag, turns = rp.get("title", f"Roleplay {rp_idx}"), rp.get("tag","Roleplay"), rp.get("turns",[])
        add_spec("04 • ROLEPLAYS", "roleplay", "hi", f"Roleplay {rp_idx}: {title}. Tone par dhyan dena.", "COACH", f"{title} ({tag})", {"rp_idx": rp_idx, "total": len(rp_list), "title": title, "tag": tag, "turns": turns, "active": -1}, "pop", 160)
        for t_idx, turn in enumerate(turns):
            spk, de = turn.get("speaker","Du"), turn.get("de","")
            add_spec("04 • ROLEPLAYS", "roleplay", "de", de, spk, de.replace("[||]", " • "), {"rp_idx": rp_idx, "total": len(rp_list), "title": title, "tag": tag, "turns": turns, "active": t_idx}, "none", 300, rp_idx*10+t_idx)

    add_spec("05 • MONOLOGUES", "title", "hi",
        "Act 5: B2 aur C1 Exam Monologues! Green pause pills par saans lo aur saath-saath shadow karo.",
        "COACH", "Act 5: B2/C1 Exam-Ready Monologues — Shadow Along!",
        {"act": "ACT 05", "title": "B2 / C1 Exam Monologues", "sub": "Monologue A (Relationships) & Monologue B (Anschluss in Deutschland)", "accent": "#38bdf8"}, "whoosh", 280)
    for m_idx, (m_title, lines) in enumerate([("Monologue A: Gute Beziehungen & Familie", CONTENT["monoA"]), ("Monologue B: Anschluss finden in Deutschland", CONTENT["monoB"])], 1):
        for l_idx, ln in enumerate(lines):
            add_spec("05 • MONOLOGUES", "monologue", "de", ln["de"], "Anna" if m_idx==1 else "Lukas", ln["de"].replace("[||]", " • "), {"title": m_title, "lines": lines, "active": l_idx}, "none", 340, l_idx)

    traps = CONTENT["traps"]
    add_spec("06 • GRAMMAR TRAPS", "title", "hi",
        "Act 6: Common Grammar Traps! Ye woh galtiyan hain jo 90 percent learners bolte waqt kar dete hain. Chalo fix karte hain.",
        "COACH", "Act 6: Stop Making These German Mistakes!",
        {"act": "ACT 06", "title": "Common Grammar Traps", "sub": f"{len(traps)} High-Frequency Mistakes & Native Fixes", "accent": "#fb7185"}, "whoosh", 260)
    for idx, tr in enumerate(traps, 1):
        wrong, right, why = tr.get("wrong","").replace("❌","").strip(), tr.get("right","").replace("✅","").strip(), tr.get("why","")
        add_spec("06 • GRAMMAR TRAPS", "trap", "hi", f"Trap {idx}. Log bolte hain: {wrong}. Ye galat hai! Kyunki {why}. Sahi suno!", "COACH", why, {"idx": idx, "total": len(traps), "wrong": wrong, "right": right, "why": why, "stage": "why"}, "pop", 160)
        add_spec("06 • GRAMMAR TRAPS", "trap", "de", right, "Anna", right, {"idx": idx, "total": len(traps), "wrong": wrong, "right": right, "why": why, "stage": "right"}, "chime", 320, idx)

    vocab_list = CONTENT["vocab"]
    add_spec("07 • VOCAB BANK", "title", "hi",
        f"Act 7: Final Rapid Vocab Bank! Poore {len(vocab_list)} real-life German chunks aur slang words — bas suno aur repeat karo!",
        "COACH", f"Act 7: Complete {len(vocab_list)} Daily German Chunks",
        {"act": "ACT 07", "title": "Complete Vocab Bank", "sub": f"All {len(vocab_list)} Topic 2 Real-Life Chunks • Rapid Audio Review", "accent": "#34d399"}, "whoosh", 260)
    ckeys = list(CHAR_TO_VOICE.keys())
    for idx, vb in enumerate(vocab_list, 1):
        de, hi = vb.get("de",""), vb.get("hi","")
        add_spec("07 • VOCAB BANK", "vocab", "de", de, ckeys[idx % len(ckeys)], f"{de} — {hi}", {"idx": idx, "total": len(vocab_list), "de": de, "hi": hi, "stage": "de"}, "none", 110, idx)
        add_spec("07 • VOCAB BANK", "vocab", "hi", hi, "COACH", f"{de} → {hi}", {"idx": idx, "total": len(vocab_list), "de": de, "hi": hi, "stage": "hi"}, "none", 200)

    add_spec("08 • OUTRO", "title", "hi",
        "Shabaash! Aapne Topic 2 ka 100 percent native material complete kar liya hai. Is video ko save karo aur roz 10 minute shadowing karo. Agla topic comment mein batao. Bis zum nächsten Mal!",
        "COACH", "Topic 2 Mastered! Like • Save • Shadow Daily",
        {"act": "COMPLETE", "title": "Topic 2 Mastered!", "sub": "Like • Save for Daily Shadowing • Comment Next Topic!", "accent": "#34d399"}, "chime", 700)

    # 3. Parallel Audio Generation
    tts_sem = asyncio.Semaphore(8)
    async def synth_edge_file(text, voice, rate="+0%"):
        clean = text.replace("[||]", ", ").replace("|", ", ").replace("❌", "").replace("✅", "").replace("⚡", "").strip()
        h = hashlib.md5(f"{voice}|{rate}|{clean}".encode("utf-8")).hexdigest()
        mp3_path = f"tts_cache/{h}.mp3"
        if not os.path.exists(mp3_path):
            async with tts_sem:
                for attempt in range(3):
                    try:
                        await edge_tts.Communicate(clean, voice=voice, rate=rate).save(mp3_path)
                        break
                    except Exception as e:
                        if attempt == 2: raise e
                        await asyncio.sleep(1.2)
        return mp3_path

    async def resolve_spec(sp):
        if sp["kind"] == "cd":
            return AudioSegment.silent(duration=2500, frame_rate=44100), "countdown", "⏱️ SPEAK NOW!"
        if sp["kind"] == "hi":
            p = await synth_edge_file(sp["text"], HINGLISH_VOICE, HINGLISH_RATE)
            return load_norm_audio(p), "coach", "COACH • Hinglish"
        pref = CHAR_TO_VOICE.get(sp["char"], "Kore")
        kt = norm_text(sp["text"]).lower()
        if (pref, kt) in embedded_by_key:
            p, vid = embedded_by_key[(pref, kt)]
            lbl = f"{sp['char']} ({VOICE_LABELS.get(vid, vid)})" if sp["layout"] == "roleplay" else VOICE_LABELS.get(vid, f"{vid} • Native DE")
            return load_norm_audio(p), "german", lbl
        if kt in embedded_by_text:
            p, vid = embedded_by_text[kt]
            lbl = f"{sp['char']} ({VOICE_LABELS.get(vid, vid)})" if sp["layout"] == "roleplay" else VOICE_LABELS.get(vid, f"{vid} • Native DE")
            return load_norm_audio(p), "german", lbl
        vid, vlbl = EDGE_DE_POOL[sp["seed"] % len(EDGE_DE_POOL)]
        p = await synth_edge_file(sp["text"], vid, "+0%")
        lbl = f"{sp['char']} ({vlbl})" if sp["layout"] == "roleplay" else vlbl
        return load_norm_audio(p), "german", lbl

    print(f"🎙️ Parallel-generating audio for all {len(SPECS)} segments...")
    resolved = await asyncio.gather(*(resolve_spec(sp) for sp in SPECS))

    TIMELINE = []
    for sp, (aud, stype, slbl) in zip(SPECS, resolved):
        if sp["pad_ms"] > 0:
            aud = aud + AudioSegment.silent(duration=sp["pad_ms"], frame_rate=44100)
        TIMELINE.append({
            "chapter": sp["chapter"], "layout": sp["layout"], "speaker_type": stype,
            "speaker_label": slbl, "audio": aud, "duration": len(aud) / 1000.0,
            "caption": sp["caption"], "payload": sp["payload"], "sfx": sp["sfx"]
        })

    chapters_seen, cur_t = [], 0.0
    for seg in TIMELINE:
        if not chapters_seen or chapters_seen[-1][1] != seg["chapter"]:
            chapters_seen.append((cur_t, seg["chapter"]))
        cur_t += seg["duration"]
    ts_text = "\n".join(f"{int(t//60):02d}:{int(t%60):02d} {ch}" for t, ch in chapters_seen)
    with open("Topic2_YouTube_Timestamps.txt", "w", encoding="utf-8") as f:
        f.write(ts_text)
    print(f"\n✅ FULL Storyboard Ready: {int(cur_t//60)}m {int(cur_t%60)}s ({len(TIMELINE)} segments) in {time.time()-T0:.1f}s!")

    # 4. Mix Master Audio + Smart Keyframes
    sr = 44100
    sfx_bank = {k: make_sfx(k, sr) for k in ["pop", "whoosh", "chime", "tick"]}
    master_audio = AudioSegment.empty()
    JOBS = []
    cum_t, total_dur = 0.0, max(0.1, cur_t)
    for s_idx, seg in enumerate(TIMELINE):
        chunk = seg["audio"]
        if sfx_bank.get(seg["sfx"]): chunk = chunk.overlay(sfx_bank[seg["sfx"]], position=0)
        master_audio += chunk
        samples = np.array(chunk.set_channels(1).get_array_of_samples(), dtype=np.float32) / 32768.0
        dur, times = seg["duration"], []
        if seg["speaker_type"] == "countdown":
            t_cur = 0.0
            while t_cur < dur - 0.02:
                dt = min(0.10, dur - t_cur); times.append((t_cur, dt)); t_cur += dt
        else:
            t_cur = 0.0
            for _ in range(4):
                if t_cur < dur - 0.02:
                    dt = min(0.07, dur - t_cur); times.append((t_cur, dt)); t_cur += dt
            while t_cur < dur - 0.02:
                dt = min(0.25, dur - t_cur); times.append((t_cur, dt)); t_cur += dt
        for lt, dt in times:
            s0, s1 = int(lt*sr), max(int(lt*sr)+1, int((lt+dt)*sr))
            sl = samples[s0:s1]
            amp = min(1.0, float(np.sqrt(np.mean(sl**2))) * 4.8) if len(sl) else 0.0
            JOBS.append((len(JOBS), s_idx, lt, dt, (cum_t + lt) / total_dur, amp))
        cum_t += dur

    if ENABLE_BGM:
        t = np.linspace(0, 8.0, int(sr*8.0), False)
        pad = (0.35*np.sin(2*np.pi*130.81*t) + 0.25*np.sin(2*np.pi*196*t) + 0.2*np.sin(2*np.pi*246.94*t) + 0.15*np.sin(2*np.pi*293.66*t)) * (0.75 + 0.25*np.sin(2*np.pi*t/8.0))
        pcm = (np.clip(pad*0.030, -1.0, 1.0)*32767).astype(np.int16)
        pseg = AudioSegment(np.column_stack((pcm, pcm)).tobytes(), frame_rate=sr, sample_width=2, channels=2)
        master_audio = master_audio.overlay((pseg * (int(math.ceil(len(master_audio)/len(pseg))) + 1))[:len(master_audio)])

    master_wav = "master_audio_full.wav"
    master_audio.export(master_wav, format="wav")
    print(f"⚡ Smart Engine scheduled {len(JOBS)} keyframes for {int(cur_t//60)}m {int(cur_t%60)}s video!")

    with open("stage.html", "w", encoding="utf-8") as f:
        f.write(STAGE_HTML)

    seg_jsons = [{k: v for k, v in s.items() if k != "audio"} for s in TIMELINE]
    stage_url = "file://" + os.path.abspath("stage.html")
    state = {"done": 0, "last_pct": -1}

    async def worker_task(browser, job_slice):
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})
        await page.goto(stage_url, wait_until="networkidle")
        for j_idx, s_idx, lt, dt, gp, amp in job_slice:
            await page.evaluate("([id, s, lt, gp, a, f]) => window.renderFrame(id, s, lt, gp, a, f)",
                                [s_idx, seg_jsons[s_idx], lt, gp, float(amp), j_idx])
            await page.screenshot(path=f"frames/f_{j_idx:06d}.jpg", type="jpeg", quality=88, animations="disabled")
            state["done"] += 1
            pct = int(state["done"] * 100 / len(JOBS))
            if pct >= state["last_pct"] + 5:
                print(f"  🔥 Parallel Rendering: {pct}% ({state['done']}/{len(JOBS)} | {time.time()-T0:.0f}s)")
                state["last_pct"] = pct
        await page.close()

    print(f"🚀 Launching {WORKERS} parallel Chromium workers...")
    chunks = [JOBS[i::WORKERS] for i in range(WORKERS)]
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox", "--disable-gpu-sandbox"])
        await asyncio.gather(*(worker_task(browser, ch) for ch in chunks))
        await browser.close()

    concat_file = "frames_list.txt"
    with open(concat_file, "w") as cf:
        for j_idx, _, _, dt, _, _ in JOBS:
            cf.write(f"file 'frames/f_{j_idx:06d}.jpg'\n")
            cf.write(f"duration {dt:.4f}\n")
        cf.write(f"file 'frames/f_{JOBS[-1][0]:06d}.jpg'\n")

    out_mp4 = "Topic2_FULL_VIRAL_ClaudeStyle_1080p.mp4"
    print("🎬 Encoding final 1080p YouTube MP4 with FFmpeg...")
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", concat_file,
        "-i", master_wav,
        "-vf", "fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest", out_mp4
    ], check=True)

    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"\n🎉 DONE in {(time.time()-T0)/60:.1f} min! Ready: {out_mp4} ({size_mb:.1f} MB)")
    print("📱 Left Explorer mein MP4 aur Topic2_YouTube_Timestamps.txt par right-click/long-press karke Download kar lo!")

if __name__ == "__main__":
    asyncio.run(main())
