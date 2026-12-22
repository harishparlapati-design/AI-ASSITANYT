"""The conversational home screen.

One page, no build step and no external assets, wired to endpoints that already
exist plus the conversation-history and upload APIs. Everything it displays
comes from the backend: the robot face follows real conversation/state events,
history is persisted per owner, and the emergency stop reports exactly what it
stopped and what it could not.

The classic dashboard stays available at ``/``; this page links to it and to
EDITH for the panels that are not part of this surface yet.
"""

PAGE = r"""<!doctype html>
<html lang="en" data-theme="system">
<head>
<meta charset="utf-8">
<title>Harry</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#0b1220">
<style>
  :root{color-scheme:light;--bg:#f4f6fb;--bg2:#ffffff;--panel:#ffffff;--line:#dde4f0;
    --text:#131a26;--dim:#5d6b83;--accent:#3f63d8;--accent2:#6384f3;--ok:#118a5b;
    --warn:#a86a12;--bad:#c33347;--shadow:0 10px 30px rgba(23,38,66,.10);--glow:rgba(99,132,243,.22)}
  html[data-theme="dark"]{color-scheme:dark;--bg:#070d18;--bg2:#0c1524;--panel:#101a2b;--line:#1e2b42;
    --text:#e8eefb;--dim:#93a5c1;--accent:#6384f3;--accent2:#8aa2ff;--ok:#5fd6a4;
    --warn:#f0b45c;--bad:#ff7887;--shadow:0 14px 40px rgba(0,0,0,.45);--glow:rgba(99,132,243,.18)}
  @media (prefers-color-scheme:dark){
    html[data-theme="system"]{color-scheme:dark;--bg:#070d18;--bg2:#0c1524;--panel:#101a2b;
      --line:#1e2b42;--text:#e8eefb;--dim:#93a5c1;--accent:#6384f3;--accent2:#8aa2ff;
      --ok:#5fd6a4;--warn:#f0b45c;--bad:#ff7887;--shadow:0 14px 40px rgba(0,0,0,.45);
      --glow:rgba(99,132,243,.18)}
  }
  *{box-sizing:border-box}
  [hidden]{display:none !important}
  html,body{height:100%}
  body{margin:0;background:var(--bg);color:var(--text);
    font:14px/1.5 Inter,"Segoe UI",system-ui,sans-serif;overflow:hidden}
  button{font:inherit;color:inherit;background:none;border:1px solid var(--line);
    border-radius:10px;padding:7px 11px;cursor:pointer;transition:border-color .15s,background .15s}
  button:hover{border-color:var(--accent)}
  button:focus-visible,a:focus-visible,input:focus-visible,textarea:focus-visible{
    outline:2px solid var(--accent);outline-offset:2px}
  button.primary{background:var(--accent);border-color:transparent;color:#fff;font-weight:600}
  button[disabled]{opacity:.5;cursor:not-allowed}
  .app{height:100vh;display:grid;grid-template-columns:268px minmax(0,1fr) 0;
    transition:grid-template-columns .18s ease}
  .app.panel-open{grid-template-columns:268px minmax(0,1fr) 330px}
  .side{background:var(--bg2);border-right:1px solid var(--line);display:flex;
    flex-direction:column;min-height:0}
  .brand{display:flex;align-items:center;gap:9px;padding:16px 16px 10px}
  .brand b{letter-spacing:.22em;font-size:12px}
  .brand small{color:var(--dim);font-size:11px}
  .dot{width:7px;height:7px;border-radius:50%;background:var(--dim);margin-left:auto}
  .dot.on{background:var(--ok)}.dot.off{background:var(--bad)}
  .side .pad{padding:0 12px}
  .newbtn{width:100%;display:flex;justify-content:center;gap:8px;font-weight:600}
  .stopbtn{width:100%;margin-top:8px;background:rgba(195,51,71,.10);
    border-color:rgba(195,51,71,.45);color:var(--bad);font-weight:700;
    letter-spacing:.04em;display:flex;align-items:center;justify-content:center;gap:8px}
  .stopbtn.on{background:var(--bad);color:#fff}
  .search{margin-top:10px;width:100%;background:var(--panel);border:1px solid var(--line);
    border-radius:9px;padding:8px 10px;color:inherit}
  .hist{flex:1;overflow:auto;padding:10px 8px 12px;min-height:0}
  .group{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);
    padding:10px 8px 4px}
  .item{position:relative;border-radius:10px;padding:8px 9px;cursor:pointer;
    display:flex;flex-direction:column;gap:2px;border:1px solid transparent}
  .item:hover{background:var(--panel);border-color:var(--line)}
  .item.active{background:var(--panel);border-color:var(--accent);box-shadow:0 0 0 1px var(--glow) inset}
  .item .t{font-size:13px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .item .p{font-size:11.5px;color:var(--dim);overflow:hidden;text-overflow:ellipsis;
    white-space:nowrap}
  .item .acts{position:absolute;right:6px;top:6px;display:none;gap:4px}
  .item:hover .acts,.item:focus-within .acts{display:flex}
  .item .acts button{padding:2px 5px;font-size:11px;border-radius:6px;background:var(--bg2)}
  .pin{color:var(--accent);font-size:10px}
  .profile{border-top:1px solid var(--line);padding:10px 12px;display:flex;gap:9px;
    align-items:center}
  .avatar{width:32px;height:32px;border-radius:50%;background:var(--accent);color:#fff;
    display:grid;place-items:center;font-weight:700;font-size:13px}
  .profile .who{font-size:12.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .profile .sub{font-size:10.5px;color:var(--dim)}
  .main{display:flex;flex-direction:column;min-width:0;min-height:0;position:relative}
  header{display:flex;align-items:center;gap:10px;padding:12px 18px;
    border-bottom:1px solid var(--line);background:var(--bg2)}
  header .title{font-weight:650;font-size:13.5px;overflow:hidden;text-overflow:ellipsis;
    white-space:nowrap;max-width:46%}
  header .sp{flex:1}
  .pill{padding:4px 9px;border-radius:99px;font-size:11px;color:var(--dim);
    border:1px solid var(--line)}
  .pill.live{color:var(--ok);border-color:rgba(17,138,91,.4)}
  .pill.bad{color:var(--bad);border-color:rgba(195,51,71,.4)}
  .themebtn{display:flex;align-items:center;gap:0;padding:0;border-radius:99px;
    background:var(--panel);border:1px solid var(--line);overflow:hidden}
  .themebtn span{display:grid;place-items:center;width:34px;height:28px;color:var(--dim)}
  .themebtn span.sel{background:var(--accent);color:#fff}
  .themebtn svg{width:15px;height:15px}
  .stage{flex:1;overflow:auto;scroll-behavior:smooth;min-height:0;
    background:radial-gradient(ellipse at 50% -10%,var(--glow),transparent 55%),var(--bg)}
  .empty{max-width:620px;margin:0 auto;padding:26px 20px 10px;text-align:center}
  .face{width:min(280px,64vw);height:auto;display:block;margin:0 auto;overflow:visible}
  .face .ear{fill:var(--panel);stroke:var(--line);stroke-width:2}
  .face .head{fill:var(--panel);stroke:var(--accent);stroke-width:2.5}
  .face .ring{fill:none;stroke:var(--accent2);stroke-width:2;opacity:.35}
  .face .eye{fill:var(--accent)}
  .face .pupil{fill:var(--bg2)}
  .face .mouth{fill:none;stroke:var(--accent);stroke-width:5;stroke-linecap:round}
  .face .label{fill:var(--dim);font:600 10px/1 Inter,system-ui;letter-spacing:.12em}
  .face[data-state="listening"] .ear{stroke:var(--accent);animation:earpulse 1.4s infinite}
  .face[data-state="listening"] .ring{opacity:.85;animation:ringpulse 1.4s infinite}
  .face[data-state="thinking"] .pupil{animation:look 1.8s infinite ease-in-out}
  .face[data-state="speaking"] .mouth{animation:talk .34s infinite alternate ease-in-out}
  .face[data-state="idle"] .eye{animation:blink 5.5s infinite}
  .face[data-state="working"] .head{stroke:var(--accent2);stroke-dasharray:14 8;
    animation:spin 6s linear infinite}
  .face[data-state="error"] .head{stroke:var(--bad)}
  .face[data-state="offline"] .eye{opacity:.3}
  .face[data-state="offline"] .mouth{opacity:.3}
  @keyframes blink{0%,96%,100%{transform:scaleY(1)}98%{transform:scaleY(.12)}}
  @keyframes earpulse{0%,100%{opacity:1}50%{opacity:.55}}
  @keyframes ringpulse{0%,100%{opacity:.25}50%{opacity:.9}}
  @keyframes look{0%,100%{transform:translateX(0)}25%{transform:translateX(-6px)}
    75%{transform:translateX(6px)}}
  @keyframes talk{from{transform:scaleY(.6)}to{transform:scaleY(1.25)}}
  @keyframes spin{to{stroke-dashoffset:-100}}
  @media (prefers-reduced-motion:reduce){
    *{animation:none !important;transition:none !important;scroll-behavior:auto !important}
  }
  .hello{margin-top:14px;font-size:22px;font-weight:650;letter-spacing:-.01em}
  .sub2{margin-top:6px;color:var(--dim);font-size:13px}
  .suggest{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:18px}
  .suggest button{font-size:12.5px;background:var(--panel)}
  .msgs{max-width:760px;margin:0 auto;padding:14px 20px 26px;display:flex;
    flex-direction:column;gap:12px}
  .msg{max-width:86%;padding:10px 13px;border-radius:14px;white-space:pre-wrap;
    word-break:break-word;border:1px solid var(--line)}
  .msg.user{align-self:flex-end;background:var(--accent);color:#fff;border-color:transparent}
  .msg.assistant{align-self:flex-start;background:var(--panel)}
  .msg .meta{font-size:10px;color:var(--dim);margin-top:6px}
  .msg.user .meta{color:rgba(255,255,255,.75)}
  .composerWrap{padding:10px 18px 16px;border-top:1px solid var(--line);background:var(--bg2)}
  .chips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:7px}
  .chip{display:flex;align-items:center;gap:7px;background:var(--panel);border:1px solid var(--line);
    border-radius:9px;padding:4px 8px;font-size:11.5px}
  .chip .bar{width:52px;height:4px;border-radius:3px;background:var(--line);overflow:hidden}
  .chip .bar i{display:block;height:100%;width:0;background:var(--accent)}
  .chip.err{border-color:var(--bad);color:var(--bad)}
  .composer{max-width:820px;margin:0 auto;display:grid;
    grid-template-columns:auto auto minmax(0,1fr) auto auto;gap:6px;align-items:end;
    background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:7px}
  .composer textarea{resize:none;border:none;background:none;color:inherit;max-height:180px;
    padding:8px 4px;font:inherit;line-height:1.45;min-height:38px}
  .composer textarea:focus{outline:none}
  .iconbtn{width:38px;height:38px;display:grid;place-items:center;border-radius:11px;padding:0}
  .iconbtn.rec{background:var(--bad);color:#fff;border-color:transparent}
  .menuwrap{position:relative}
  .menu{position:absolute;left:0;bottom:46px;width:250px;background:var(--panel);
    border:1px solid var(--line);border-radius:12px;padding:6px;box-shadow:var(--shadow);
    display:none;z-index:20}
  .menu.open{display:block}
  .menu button{display:flex;width:100%;justify-content:space-between;align-items:center;
    border:none;border-radius:8px;padding:8px 9px;text-align:left;font-size:12.5px}
  .menu button:hover{background:var(--bg2)}
  .menu small{color:var(--dim);font-size:10.5px}
  .preview{border-left:1px solid var(--line);background:var(--bg2);overflow:auto;
    padding:14px;min-width:0}
  .preview h3{margin:0 0 8px;font-size:11px;letter-spacing:.12em;text-transform:uppercase;
    color:var(--dim)}
  .preview .block{border:1px solid var(--line);border-radius:11px;padding:11px;
    margin-bottom:10px;font-size:12.5px}
  .preview img{max-width:100%;border-radius:8px;display:block;margin-top:8px}
  .preview pre{white-space:pre-wrap;word-break:break-word;font:11.5px/1.5 ui-monospace,Consolas,monospace;
    margin:6px 0 0;max-height:240px;overflow:auto;color:var(--dim)}
  .toast{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);background:var(--panel);
    border:1px solid var(--line);border-radius:12px;padding:10px 14px;box-shadow:var(--shadow);
    max-width:min(560px,92vw);font-size:12.5px;display:none;z-index:40}
  .toast.show{display:block}
  .toast b{display:block;margin-bottom:4px}
  .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
  .mobileonly{display:none}
  @media (max-width:900px){
    .app,.app.panel-open{grid-template-columns:minmax(0,1fr) 0}
    .side{position:fixed;inset:0 auto 0 0;width:286px;z-index:30;transform:translateX(-100%);
      transition:transform .18s ease;box-shadow:var(--shadow)}
    .app.nav-open .side{transform:none}
    .app.panel-open .preview{position:fixed;inset:0 0 0 auto;width:min(360px,92vw);z-index:30;
      box-shadow:var(--shadow)}
    .mobileonly{display:inline-flex}
    header .title{max-width:38%}
  }
</style></head>
<body>
<div class="app" id="app">
  <aside class="side" aria-label="Conversations">
    <div class="brand"><b>HARRY</b><small id="modeTag">assistant</small>
      <span class="dot" id="conn" title="event stream"></span></div>
    <div class="pad">
      <button class="newbtn primary" id="newBtn">+ New conversation</button>
      <button class="stopbtn" id="stopAll" title="Stop generation, speech, jobs and screen sharing (Esc twice)">
        <span aria-hidden="true">■</span> Emergency Stop</button>
      <input class="search" id="search" type="search" placeholder="Search conversations"
             aria-label="Search conversations">
    </div>
    <div class="hist" id="hist" aria-live="polite"></div>
    <div class="profile">
      <div class="avatar" id="avatar">H</div>
      <div style="min-width:0">
        <div class="who" id="who">Local workspace</div>
        <div class="sub"><a href="/classic">Classic dashboard</a> · <a href="/admin">EDITH</a></div>
      </div>
    </div>
  </aside>

  <main class="main">
    <header>
      <button class="iconbtn mobileonly" id="navBtn" aria-label="Open conversations">☰</button>
      <div class="title" id="convTitle">New conversation</div>
      <div class="sp"></div>
      <span class="pill" id="statusPill" aria-live="polite">idle</span>
      <button class="themebtn" id="themeBtn" aria-label="Theme: system">
        <span id="themeLight" title="Light"><svg viewBox="0 0 24 24" fill="none"
          stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4.2"/>
          <path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M19.1 4.9l-1.8 1.8M6.7 17.3l-1.8 1.8"/></svg></span>
        <span id="themeSystem" title="System"><svg viewBox="0 0 24 24" fill="none"
          stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="13" rx="2"/>
          <path d="M8 21h8"/></svg></span>
        <span id="themeDark" title="Dark"><svg viewBox="0 0 24 24" fill="none"
          stroke="currentColor" stroke-width="2"><path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z"/></svg></span>
      </button>
      <button class="iconbtn" id="panelBtn" aria-pressed="false" aria-label="Toggle preview panel">▤</button>
    </header>

    <section class="stage" id="stage" aria-label="Conversation">
      <div class="empty" id="empty">
        <svg class="face" id="face" data-state="idle" viewBox="0 0 260 205" role="img"
             aria-labelledby="faceLabel">
          <title>Harry's status face</title>
          <text id="faceLabel" class="label" x="130" y="200" text-anchor="middle">IDLE</text>
          <rect class="ear" x="4" y="72" width="26" height="62" rx="12"/>
          <rect class="ear" x="230" y="72" width="26" height="62" rx="12"/>
          <circle class="ring" cx="17" cy="103" r="8"/>
          <circle class="ring" cx="243" cy="103" r="8"/>
          <rect class="head" x="34" y="28" width="192" height="150" rx="44"/>
          <g class="eye" id="eyeLeft"><ellipse cx="96" cy="92" rx="15" ry="19"/>
            <circle class="pupil" cx="96" cy="94" r="6"/></g>
          <g class="eye" id="eyeRight"><ellipse cx="164" cy="92" rx="15" ry="19"/>
            <circle class="pupil" cx="164" cy="94" r="6"/></g>
          <path class="mouth" id="mouth" d="M108 145 q22 15 44 0"/>
          <circle cx="130" cy="52" r="3.4" fill="currentColor" opacity=".45"/>
        </svg>
        <div class="hello">Hello, I'm Harry.</div>
        <div class="sub2">Ask me anything, attach a file, or talk. I'll show my plan and my
          evidence while I work.</div>
        <div class="suggest" id="suggest"></div>
      </div>
      <div class="msgs" id="msgs"></div>
    </section>

    <div class="composerWrap">
      <div class="chips" id="chips"></div>
      <form class="composer" id="composer">
        <div class="menuwrap">
          <button type="button" class="iconbtn" id="plusBtn" aria-haspopup="true"
                  aria-expanded="false" aria-label="Add an attachment or action">+</button>
          <div class="menu" id="plusMenu" role="menu">
            <button type="button" data-act="files">Upload files <small>any accepted type</small></button>
            <button type="button" data-act="images">Attach image <small>png, jpg, webp, gif</small></button>
            <button type="button" data-act="docs">Attach document <small>pdf, docx, xlsx, txt</small></button>
            <button type="button" data-act="screen" disabled>Share screen <small>not available yet</small></button>
            <button type="button" data-act="camera" disabled>Camera capture <small>not available yet</small></button>
            <button type="button" data-act="document" data-open="/classic">Create document <small>classic dashboard</small></button>
            <button type="button" data-act="edith" data-open="/admin">Open EDITH <small>admin panel</small></button>
          </div>
        </div>
        <button type="button" class="iconbtn" id="micBtn" aria-pressed="false"
                aria-label="Start voice input">🎙</button>
        <textarea id="input" rows="1" placeholder="Ask Harry anything… (Enter to send, Shift+Enter for a new line)"
                  aria-label="Message Harry"></textarea>
        <button type="button" class="iconbtn" id="stopBtn" hidden aria-label="Stop generating">■</button>
        <button type="submit" class="primary" id="sendBtn">Send</button>
      </form>
      <input type="file" id="fileInput" hidden multiple>
    </div>

    <div class="toast" id="toast" role="status" aria-live="polite"></div>
  </main>

  <aside class="preview" id="preview" aria-label="Preview and progress" hidden>
    <h3>This conversation</h3>
    <div class="block" id="pvConv">No conversation selected.</div>
    <h3>Task progress</h3>
    <div class="block" id="pvTask">No task is running.</div>
    <h3>Attachments</h3>
    <div class="block" id="pvFiles">Nothing attached.</div>
    <div class="block" id="pvStop" hidden></div>
  </aside>
</div>

<script>
const $ = (id) => document.getElementById(id);
const app = $('app');
const state = {
  conversations: [], current: null, messages: [], attachments: [],
  busy: false, requestId: null, face: 'idle', theme: 'system', es: null, taskId: null
};

async function api(path, options = {}) {
  const init = {method: options.method || 'GET', headers: {}, credentials: 'same-origin'};
  if (options.body !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(options.body);
  }
  const response = await fetch(path, init);
  let data = {};
  try { data = await response.json(); } catch (e) {}
  if (!response.ok) {
    const error = new Error((data && data.error) || ('HTTP ' + response.status));
    error.status = response.status;
    throw error;
  }
  return data;
}

function toast(title, body) {
  const el = $('toast');
  el.innerHTML = '<b>' + escapeHtml(title) + '</b>' + escapeHtml(body || '');
  el.classList.add('show');
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove('show'), 6000);
}
function escapeHtml(value) {
  return String(value == null ? '' : value).replace(/[&<>"']/g, (c) => (
    {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
}
function when(ts) {
  if (!ts) return '';
  const seconds = Math.max(0, Math.round(Date.now() / 1000 - ts));
  if (seconds < 60) return 'just now';
  if (seconds < 3600) return Math.round(seconds / 60) + 'm ago';
  if (seconds < 86400) return Math.round(seconds / 3600) + 'h ago';
  return new Date(ts * 1000).toLocaleDateString();
}

const FACE_TEXT = {idle: 'IDLE', listening: 'LISTENING', thinking: 'THINKING',
  speaking: 'SPEAKING', working: 'WORKING', paused: 'PAUSED', muted: 'MUTED',
  error: 'ERROR', offline: 'OFFLINE'};
function setFace(next) {
  state.face = next;
  const face = $('face');
  if (!face) return;
  face.dataset.state = next;
  $('faceLabel').textContent = FACE_TEXT[next] || String(next).toUpperCase();
  face.setAttribute('aria-label', 'Harry is ' + (FACE_TEXT[next] || next).toLowerCase());
  const pill = $('statusPill');
  pill.textContent = (FACE_TEXT[next] || next).toLowerCase();
  pill.className = 'pill' + (next === 'error' || next === 'offline' ? ' bad'
    : next === 'idle' ? '' : ' live');
}

const THEMES = ['light', 'system', 'dark'];
function paintTheme() {
  document.documentElement.dataset.theme = state.theme;
  ['light', 'system', 'dark'].forEach((name) => {
    const el = $('theme' + name.charAt(0).toUpperCase() + name.slice(1));
    if (el) el.classList.toggle('sel', name === state.theme);
  });
  $('themeBtn').setAttribute('aria-label', 'Theme: ' + state.theme + ' (click to change)');
}
async function cycleTheme() {
  const index = THEMES.indexOf(state.theme);
  state.theme = THEMES[(index + 1) % THEMES.length];
  paintTheme();
  try {
    await api('/api/preferences', {method: 'POST', body: {theme: state.theme}});
  } catch (e) {
    toast('Theme was applied on this device only', e.message);
  }
}

function groupOf(item) {
  if (item.pinned) return 'Pinned';
  const age = Date.now() / 1000 - (item.updated || 0);
  if (age < 86400) return 'Today';
  if (age < 86400 * 7) return 'This week';
  return 'Earlier';
}
function renderHistory() {
  const hist = $('hist');
  if (!state.conversations.length) {
    hist.innerHTML = '<div class="group">No conversations yet</div>';
    return;
  }
  const groups = {};
  state.conversations.forEach((item) => {
    const key = item.folder ? ('Folder · ' + item.folder) : groupOf(item);
    (groups[key] = groups[key] || []).push(item);
  });
  hist.innerHTML = Object.keys(groups).map((name) =>
    '<div class="group">' + escapeHtml(name) + '</div>' + groups[name].map((item) =>
      '<div class="item' + (state.current === item.id ? ' active' : '') +
      '" role="button" tabindex="0" data-id="' + item.id + '">' +
      '<div class="t">' + (item.pinned ? '<span class="pin">★ </span>' : '') +
      escapeHtml(item.title) + '</div><div class="p">' +
      escapeHtml(item.preview || 'empty') + ' · ' + when(item.updated) + '</div>' +
      '<div class="acts">' +
      '<button data-act="pin" title="Pin or unpin">' + (item.pinned ? '☆' : '★') + '</button>' +
      '<button data-act="rename" title="Rename">✎</button>' +
      '<button data-act="folder" title="Move to folder">▤</button>' +
      '<button data-act="delete" title="Delete">🗑</button></div></div>').join('')).join('');
}
async function loadHistory() {
  const query = $('search').value.trim();
  // Typing fires several loads; only the newest answer may render.
  const seq = (loadHistory.seq = (loadHistory.seq || 0) + 1);
  try {
    const data = await api('/api/conversations' + (query ? '?q=' + encodeURIComponent(query) : ''));
    if (seq !== loadHistory.seq) return;
    state.conversations = data.conversations || [];
    renderHistory();
  } catch (e) {
    if (seq === loadHistory.seq) {
      $('hist').innerHTML = '<div class="group">History unavailable</div>';
    }
  }
}
async function openConversation(id) {
  try {
    const data = await api('/api/conversations/' + encodeURIComponent(id));
    state.current = id;
    state.messages = data.conversation.messages || [];
    $('convTitle').textContent = data.conversation.title;
    state.taskId = null;
    renderMessages();
    renderPreview();
    renderHistory();
    app.classList.remove('nav-open');
  } catch (e) {
    toast('Could not open that conversation', e.message);
  }
}
function renderMessages() {
  const box = $('msgs');
  box.innerHTML = state.messages.map((message) =>
    '<div class="msg ' + (message.role === 'assistant' ? 'assistant' : 'user') + '">' +
    escapeHtml(message.text) + '<div class="meta">' + escapeHtml(message.role) +
    ' · ' + when(message.ts) + '</div></div>').join('');
  $('empty').hidden = state.messages.length > 0;
  $('stage').scrollTop = $('stage').scrollHeight;
}
function pushMessage(role, text) {
  state.messages.push({role: role, text: text, ts: Date.now() / 1000});
  renderMessages();
}
async function newConversation() {
  try {
    const data = await api('/api/conversations', {method: 'POST', body: {}});
    state.current = data.conversation.id;
    state.messages = [];
    $('convTitle').textContent = data.conversation.title;
    renderMessages();
    await loadHistory();
    renderPreview();
    $('input').focus();
  } catch (e) {
    toast('Could not start a conversation', e.message);
  }
}

function currentStreamBubble() {
  let bubble = document.getElementById('streamBubble');
  if (!bubble) {
    bubble = document.createElement('div');
    bubble.id = 'streamBubble';
    bubble.className = 'msg assistant';
    $('msgs').appendChild(bubble);
  }
  return bubble;
}
async function send(text) {
  const message = String(text || '').trim();
  if ((!message && !state.attachments.length) || state.busy) return;
  if (!state.current) {
    try {
      const created = await api('/api/conversations', {method: 'POST', body: {}});
      state.current = created.conversation.id;
    } catch (e) {
      toast('Could not start a conversation', e.message);
      return;
    }
  }
  if (state.attachments.some((item) => !item.ok || !item.id)) {
    toast('Attachment still uploading', 'Wait for every file to finish uploading before sending.');
    return;
  }
  const requestId = 'ui-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
  state.requestId = requestId;
  state.busy = true;
  $('sendBtn').hidden = true;
  $('stopBtn').hidden = false;
  $('input').value = '';
  $('input').style.height = 'auto';
  const readyAttachments = state.attachments.filter((item) => item.ok && item.id);
  const attachmentNames = readyAttachments.map((item) => item.name);
  pushMessage('user', attachmentNames.length
    ? message + '\n[Attached: ' + attachmentNames.join(', ') + ']'
    : message);
  setFace('thinking');
  const payload = {text: message, request_id: requestId, conversation_id: state.current};
  if (readyAttachments.length) {
    payload.attachments = readyAttachments.map((item) => item.id);
  }
  try {
    await api('/api/chat', {method: 'POST', body: payload});
    if (readyAttachments.length) {
      state.attachments = state.attachments.filter((item) => !readyAttachments.includes(item));
      renderPreview();
    }
  } catch (e) {
    finishRequest();
    toast('Harry could not take that request', e.message);
    setFace('error');
    return;
  }
  pollForAnswer(requestId);
}
function finishRequest() {
  state.busy = false;
  $('sendBtn').hidden = false;
  $('stopBtn').hidden = true;
  state.requestId = null;
  const bubble = document.getElementById('streamBubble');
  if (bubble) bubble.removeAttribute('id');
}
async function pollForAnswer(requestId) {
  const started = Date.now();
  while (state.requestId === requestId && Date.now() - started < 180000) {
    await new Promise((resolve) => setTimeout(resolve, 700));
    if (state.requestId !== requestId) return;
    try {
      const data = await api('/api/request/' + encodeURIComponent(requestId));
      if (data.status === 'done' && data.response) {
        deliverAnswer(data.response);
      } else if (data.status === 'error' || data.status === 'cancelled') {
        finishRequest();
        setFace(data.status === 'cancelled' ? 'idle' : 'error');
        toast(data.status === 'cancelled' ? 'Stopped' : 'Harry hit an error',
              data.error || '');
      }
    } catch (e) { }
  }
}
function deliverAnswer(text) {
  if (!text) return;
  const bubble = document.getElementById('streamBubble');
  if (bubble) bubble.remove();
  if (!state.messages.length || state.messages[state.messages.length - 1].text !== text) {
    pushMessage('assistant', text);
  }
  finishRequest();
  refreshBusy();
  loadHistory();
}

function connectEvents() {
  if (!window.EventSource) {
    $('conn').className = 'dot off';
    $('conn').title = 'live events unavailable in this browser';
    return;
  }
  const source = new EventSource('/api/stream');
  state.es = source;
  source.onopen = () => { $('conn').className = 'dot on'; $('conn').title = 'live events connected'; };
  source.onerror = () => { $('conn').className = 'dot off'; $('conn').title = 'live events reconnecting'; };
  source.addEventListener('conversation_state', (event) => {
    const data = JSON.parse(event.data);
    if (data.state === 'listening') setFace('listening');
    else if (data.state === 'thinking') setFace('thinking');
    else if (data.state === 'speaking') setFace('speaking');
    else if (data.state === 'muted') setFace('muted');
    else if (data.state === 'error') setFace('error');
    else if (!state.busy) setFace('idle');
  });
  source.addEventListener('assistant_delta', (event) => {
    const data = JSON.parse(event.data);
    if (data.request_id !== state.requestId) return;
    const bubble = currentStreamBubble();
    bubble.dataset.raw = (bubble.dataset.raw || '') + (data.text || '');
    bubble.textContent = bubble.dataset.raw;
  });
  source.addEventListener('assistant_message', (event) => {
    const data = JSON.parse(event.data);
    if (state.requestId && data.request_id && data.request_id !== state.requestId) return;
    deliverAnswer((data && data.text) || '');
  });
  source.addEventListener('task_status', (event) => {
    const data = JSON.parse(event.data);
    state.taskId = data.id;
    const running = ['EXECUTING', 'VERIFYING', 'PLANNING', 'RETRYING'].indexOf(data.status) >= 0;
    if (running) setFace(state.busy ? 'thinking' : 'working');
    renderPreviewTask(data);
    if (['COMPLETED', 'FAILED', 'CANCELLED'].indexOf(data.status) >= 0 && !state.busy) {
      setFace(data.status === 'FAILED' ? 'error' : 'idle');
    }
  });
  source.addEventListener('task_step_done', (event) => {
    const data = JSON.parse(event.data);
    $('pvTask').innerHTML = '<b>' + escapeHtml(data.step || 'step') + '</b><pre>' +
      escapeHtml(String(data.result || '')) + '</pre>';
  });
  source.addEventListener('development_proposed', (event) => {
    const data = JSON.parse(event.data);
    $('pvTask').innerHTML = '<b>Development run</b><pre>' + escapeHtml(data.run_id || '') +
      '\nstatus: ' + escapeHtml(data.status || '') + '</pre>';
  });
  source.addEventListener('emergency_stop', () => {
    setFace('idle');
    finishRequest();
  });
}

async function emergencyStop() {
  const stopped = [], failed = [];
  const button = $('stopAll');
  button.classList.add('on');
  try { await api('/api/stop', {method: 'POST', body: {}}); stopped.push('generation and speech'); }
  catch (e) { failed.push('generation stop: ' + e.message); }
  finishRequest();
  setFace('idle');
  try {
    const jobs = await api('/api/jobs');
    const running = (jobs.jobs || []).filter((job) =>
      job.state === 'running' || job.state === 'queued');
    for (const job of running) {
      try {
        await api('/api/jobs/' + encodeURIComponent(job.id) + '/cancel', {method: 'POST', body: {}});
        stopped.push('job ' + (job.kind || job.id));
      } catch (e) { failed.push('job ' + job.id + ': ' + e.message); }
    }
  } catch (e) { failed.push('job list: ' + e.message); }
  try { await api('/api/speech/stop', {method: 'POST', body: {}}); stopped.push('speech playback'); }
  catch (e) { failed.push('speech: ' + e.message); }
  try {
    const screen = await api('/api/screen');
    if (screen && screen.active) {
      await api('/api/screen', {method: 'POST', body: {action: 'stop'}});
      stopped.push('screen sharing');
    }
  } catch (e) { failed.push('screen: ' + e.message); }
  try {
    const conversation = await api('/api/conversation');
    if (conversation && conversation.running) {
      await api('/api/conversation', {method: 'POST', body: {action: 'stop'}});
      stopped.push('microphone loop');
    }
  } catch (e) { failed.push('microphone: ' + e.message); }
  const panel = $('pvStop');
  panel.hidden = false;
  panel.innerHTML = '<b>Emergency stop</b><br>Stopped: ' +
    escapeHtml(stopped.join(', ') || 'nothing was running') +
    (failed.length ? '<br><span style="color:var(--bad)">Could not stop: ' +
      escapeHtml(failed.join('; ')) + '</span>' : '') +
    '<br><button type="button" style="margin-top:8px" onclick="resumeAfterStop()">Resume work</button>';
  toast('Emergency stop', stopped.length ? 'Stopped ' + stopped.length + ' operation(s).'
    : 'Nothing was running.');
  setTimeout(() => button.classList.remove('on'), 4000);
  await refreshBusy();
}
async function resumeAfterStop() {
  try {
    await api('/api/stop/resume', {method: 'POST', body: {}});
    $('pvStop').hidden = true;
    toast('Ready again', 'Emergency stop lifted.');
  } catch (e) { toast('Could not resume', e.message); }
}

function acceptFor(kind) {
  if (kind === 'images') return 'image/*';
  if (kind === 'docs') return '.pdf,.docx,.xlsx,.pptx,.txt,.md,.csv,.json';
  return 'image/*,.pdf,.docx,.xlsx,.pptx,.txt,.md,.csv,.json,.mp3,.wav,.m4a,.mp4,.webm';
}
function pickFiles(kind) {
  const input = $('fileInput');
  input.accept = acceptFor(kind);
  input.click();
}
function uploadFile(file) {
  const chip = document.createElement('div');
  chip.className = 'chip';
  chip.innerHTML = '<span>' + escapeHtml(file.name) + '</span><span class="bar"><i></i></span>';
  $('chips').appendChild(chip);
  const entry = {name: file.name, id: null, kind: null, url: null, ok: false};
  state.attachments.push(entry);
  const form = new FormData();
  form.append('file', file);
  const request = new XMLHttpRequest();
  request.open('POST', '/api/upload');
  request.upload.onprogress = (event) => {
    if (event.lengthComputable) {
      chip.querySelector('i').style.width =
        Math.round((event.loaded / event.total) * 100) + '%';
    }
  };
  request.onload = () => {
    let data = {};
    try { data = JSON.parse(request.responseText || '{}'); } catch (e) {}
    if (request.status === 201 && data.file) {
      entry.id = data.file.id; entry.kind = data.file.kind;
      entry.url = data.file.url; entry.ok = true;
      chip.innerHTML = '<span>' + escapeHtml(data.file.name) + '</span>' +
        '<small>' + escapeHtml(data.file.kind) + '</small>' +
        '<button type="button" aria-label="Remove">×</button>';
      chip.querySelector('button').onclick = () => {
        state.attachments = state.attachments.filter((item) => item !== entry);
        chip.remove();
        renderPreview();
      };
      renderPreview();
    } else {
      chip.className = 'chip err';
      chip.innerHTML = '<span>' + escapeHtml(file.name) + '</span><small>' +
        escapeHtml((data && data.error) || ('HTTP ' + request.status)) + '</small>';
      state.attachments = state.attachments.filter((item) => item !== entry);
    }
  };
  request.onerror = () => {
    chip.className = 'chip err';
    chip.textContent = file.name + ' — upload failed';
  };
  request.send(form);
}
function renderPreview() {
  const box = $('pvFiles');
  if (!state.attachments.length) {
    box.textContent = 'Nothing attached.';
  } else {
  box.innerHTML = state.attachments.map((item) =>
    '<div style="margin-bottom:10px"><b>' + escapeHtml(item.name) + '</b>' +
    (item.kind === 'image' && item.url ? '<img src="' + escapeHtml(item.url) + '" alt="' +
      escapeHtml(item.name) + '">' : '') +
    (item.kind === 'text' && item.url ? '<pre data-texturl="' + escapeHtml(item.url) +
      '">loading…</pre>' : '') + '</div>').join('');
  box.querySelectorAll('pre[data-texturl]').forEach(async (node) => {
    try {
      const response = await fetch(node.dataset.texturl);
      const body = await response.text();
      node.textContent = body.slice(0, 4000);
    } catch (e) { node.textContent = 'preview unavailable'; }
  });
  }
  const conversation = state.conversations.find((item) => item.id === state.current);
  $('pvConv').innerHTML = conversation
    ? '<b>' + escapeHtml(conversation.title) + '</b><br>' +
      escapeHtml(String(conversation.messages || 0)) + ' messages · ' +
      escapeHtml(when(conversation.updated))
    : 'No conversation selected.';
  if (app.classList.contains('panel-open')) $('preview').hidden = false;
}
function renderPreviewTask(task) {
  $('pvTask').innerHTML = '<b>' + escapeHtml(task.title || task.id || 'task') + '</b>' +
    '<pre>status: ' + escapeHtml(task.status || '') + '</pre>';
}

async function refreshBusy() {
  try {
    const data = await api('/api/state');
    const busy = !!data.busy;
    if (!state.busy && busy) setFace('thinking');
    if (!state.busy && data.speaking) setFace('speaking');
    else if (!state.busy && !busy) setFace('idle');
    const running = (data.tasks || []).find((task) =>
      ['EXECUTING', 'PLANNING', 'VERIFYING', 'RETRYING'].indexOf(task.status) >= 0);
    if (running) {
      state.taskId = running.id;
      renderPreviewTask(running);
    }
  } catch (e) {
    setFace('offline');
    $('conn').className = 'dot off';
  }
}

async function boot() {
  try {
    const prefs = await api('/api/preferences');
    state.theme = prefs.theme || 'system';
    paintTheme();
    if (prefs.account) {
      const name = prefs.account.name || prefs.account.email;
      if (name) {
        $('who').textContent = name;
        $('avatar').textContent = String(name).charAt(0).toUpperCase();
      }
    }
  } catch (e) { paintTheme(); }
  await loadHistory();
  renderPreview();
  connectEvents();
  await refreshBusy();
  $('suggest').innerHTML = ['What can you do?', 'Summarise my latest document',
    'Run a system check'].map((text) =>
    '<button type="button" data-say="' + escapeHtml(text) + '">' + escapeHtml(text) +
    '</button>').join('');
}

$('newBtn').onclick = newConversation;
$('stopAll').onclick = emergencyStop;
$('themeBtn').onclick = cycleTheme;
$('panelBtn').onclick = () => {
  const open = !app.classList.contains('panel-open');
  app.classList.toggle('panel-open', open);
  $('preview').hidden = !open;
  $('panelBtn').setAttribute('aria-pressed', String(open));
  renderPreview();
};
$('navBtn').onclick = () => app.classList.toggle('nav-open');
$('search').addEventListener('input', () => {
  clearTimeout(boot._search);
  boot._search = setTimeout(loadHistory, 250);
});
$('hist').addEventListener('click', async (event) => {
  const item = event.target.closest('.item');
  if (!item) return;
  const id = item.dataset.id;
  const action = event.target.closest('button') && event.target.closest('button').dataset.act;
  if (!action) { openConversation(id); return; }
  event.stopPropagation();
  const conversation = state.conversations.find((entry) => entry.id === id) || {};
  try {
    if (action === 'rename') {
      const title = prompt('Rename conversation', conversation.title || '');
      if (!title) return;
      await api('/api/conversations/' + id, {method: 'PATCH', body: {title: title}});
    } else if (action === 'pin') {
      await api('/api/conversations/' + id,
        {method: 'PATCH', body: {pinned: !conversation.pinned}});
    } else if (action === 'folder') {
      const folder = prompt('Folder name (empty to remove)', conversation.folder || '');
      await api('/api/conversations/' + id,
        {method: 'PATCH', body: {folder: folder || ''}});
    } else if (action === 'delete') {
      if (!confirm('Delete "' + (conversation.title || 'this conversation') + '"? This cannot be undone.')) return;
      await api('/api/conversations/' + id, {method: 'DELETE'});
      if (state.current === id) {
        state.current = null; state.messages = [];
        $('convTitle').textContent = 'New conversation';
        renderMessages();
      }
    }
    await loadHistory();
    renderPreview();
  } catch (e) { toast('That change did not save', e.message); }
});
$('plusBtn').onclick = () => {
  const menu = $('plusMenu');
  const open = !menu.classList.contains('open');
  menu.classList.toggle('open', open);
  $('plusBtn').setAttribute('aria-expanded', String(open));
};
$('plusMenu').addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button || button.disabled) return;
  $('plusMenu').classList.remove('open');
  if (button.dataset.open) { window.location.href = button.dataset.open; return; }
  if (['files', 'images', 'docs'].indexOf(button.dataset.act) >= 0) pickFiles(button.dataset.act);
});
$('fileInput').addEventListener('change', (event) => {
  Array.from(event.target.files || []).forEach(uploadFile);
  event.target.value = '';
});
$('composer').addEventListener('dragover', (event) => {
  event.preventDefault();
  $('composer').style.borderColor = 'var(--accent)';
});
$('composer').addEventListener('dragleave', () => {
  $('composer').style.borderColor = 'var(--line)';
});
$('composer').addEventListener('drop', (event) => {
  event.preventDefault();
  $('composer').style.borderColor = 'var(--line)';
  Array.from((event.dataTransfer && event.dataTransfer.files) || []).forEach(uploadFile);
});
$('composer').addEventListener('submit', (event) => {
  event.preventDefault();
  send($('input').value);
});
$('stopBtn').onclick = async () => {
  try { await api('/api/stop', {method: 'POST', body: {}}); }
  catch (e) { toast('Stop failed', e.message); }
  finishRequest();
  setFace('idle');
};
$('input').addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    send($('input').value);
  }
});
$('input').addEventListener('input', () => {
  const box = $('input');
  box.style.height = 'auto';
  box.style.height = Math.min(box.scrollHeight, 180) + 'px';
});
$('suggest').addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button) return;
  send(button.dataset.say);
});

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognizer = null;
if (!Recognition) {
  $('micBtn').disabled = true;
  $('micBtn').title = 'Voice input is not available in this browser';
  $('micBtn').setAttribute('aria-label', 'Voice input unavailable in this browser');
} else {
  $('micBtn').onclick = () => {
    if (recognizer) {
      recognizer.stop();
      return;
    }
    recognizer = new Recognition();
    recognizer.lang = 'en-IN';
    recognizer.interimResults = true;
    recognizer.continuous = false;
    recognizer.onstart = () => {
      $('micBtn').classList.add('rec');
      $('micBtn').setAttribute('aria-pressed', 'true');
      setFace('listening');
    };
    recognizer.onresult = (event) => {
      let text = '';
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        text += event.results[index][0].transcript;
      }
      $('input').value = text;
    };
    recognizer.onerror = (event) => {
      toast('Voice input stopped', event.error === 'not-allowed'
        ? 'Microphone permission was refused.' : String(event.error || 'unknown error'));
    };
    recognizer.onend = () => {
      $('micBtn').classList.remove('rec');
      $('micBtn').setAttribute('aria-pressed', 'false');
      recognizer = null;
      setFace(state.busy ? 'thinking' : 'idle');
      if ($('input').value.trim()) $('input').focus();
    };
    try { recognizer.start(); }
    catch (e) { toast('Could not start the microphone', e.message); recognizer = null; }
  };
}

let lastEscape = 0;
document.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  const now = Date.now();
  if (now - lastEscape < 900) { emergencyStop(); lastEscape = 0; }
  else lastEscape = now;
});

setInterval(() => { if (!document.hidden) refreshBusy(); }, 5000);
boot();
</script>
</body></html>
"""
