#!/usr/bin/env python3
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import os
import re
import json
import urllib.parse

#有一小段用了AI写的代码，2026年11月23日在人工智能课写的代码，实在是没时间了，叫豆包帮我写了一小点，然后我改进了
#config.txt格式是这样的:
#music_dir=/storage/emulated/0/Music
#不要写相对路径
#你个扎啤
#此为肥牛饭网页播放器，懒得写介绍了自己README

CONFIG_FILE = 'config.txt'
MUSIC_DIR = 'my-music'

BARS_PNG = 'visualizer-bars.png'
BARS_PNG_CELLS = 15

META_JS = 'music-metadata.js'

def resolve_music_path(path):
    path = path.strip()
    if re.match(r'^[a-zA-Z]:[/\\\\]', path):
        return os.path.normpath(path)
    elif path.startswith('/'):
        return os.path.normpath(path)
    else:
        return os.path.normpath(os.path.join(os.getcwd(), path))

def load_config():
    global MUSIC_DIR
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if '=' in line:
                            key, value = line.split('=', 1)
                            key = key.strip().lower()
                            value = value.strip()
                            if key == 'music_dir':
                                MUSIC_DIR = resolve_music_path(value)
                        else:
                            MUSIC_DIR = resolve_music_path(line)
            print(f'CONFIG FILE IS: {CONFIG_FILE}')
            print(f'MUSIC DIR: {MUSIC_DIR}')
        else:
            print(f'Not find {CONFIG_FILE}, Use Default dir: {MUSIC_DIR}')
            MUSIC_DIR = os.path.normpath(os.path.join(os.getcwd(), MUSIC_DIR))
    except Exception as e:
        print(f'E: Read "config.txt" Error: {e}')
        MUSIC_DIR = os.path.normpath(os.path.join(os.getcwd(), 'my-music'))

load_config()
print(f'Music dir(Confirmed): {MUSIC_DIR}')

HTML_PAGE = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#2b2b2e">
<title>板栗网页播放器(MUSIC)</title>
<style>
:root{{
  --bg:#2b2b2e;
  --panel:#333338;
  --panel2:#3b3b41;
  --line:#46464d;
  --text:#dcdce0;
  --muted:#9b9ba3;
  --accent:#4fd1c5;
}}
*{{box-sizing:border-box;}}
html,body{{height:100%;}}
body{{
  margin:0;
  display:flex;
  flex-direction:column;
  height:100dvh;
  background:var(--bg);
  color:var(--text);
  font-family:system-ui,-apple-system,"Noto Sans SC","PingFang SC",sans-serif;
  -webkit-tap-highlight-color:transparent;
}}

/* ---------- 主布局：电脑左右 / 手机上下 ---------- */
.app{{
  flex:1 1 auto;
  min-height:0;
  display:grid;
  grid-template-columns:minmax(0,1fr) 340px;
  gap:14px;
  padding:14px 14px 0;
}}
.stage{{
  min-width:0;
  min-height:0;
  display:flex;
  flex-direction:column;
  background:var(--panel);
  border:1px solid var(--line);
  border-radius:12px;
  overflow:hidden;
}}
#viz{{
  flex:1 1 auto;
  min-height:0;
  width:100%;
  display:block;
  background:#232326;
}}

/* ---------- 可视化下方调节条 ---------- */
.tune{{
  flex:0 0 auto;
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  gap:10px 20px;
  padding:10px 14px;
  border-top:1px solid var(--line);
  background:var(--panel2);
  font-size:13px;
  color:var(--muted);
}}
.tune label{{display:flex;align-items:center;gap:8px;}}
.tune .val{{min-width:34px;color:var(--text);font-variant-numeric:tabular-nums;}}
.tune .hint{{font-size:12px;color:#7b7b84;}}
input[type=range]{{
  -webkit-appearance:none;
  appearance:none;
  width:110px;
  height:16px;
  background:transparent;
  cursor:pointer;
}}
input[type=range]::-webkit-slider-runnable-track{{height:4px;background:#4b4b52;border-radius:2px;}}
input[type=range]::-webkit-slider-thumb{{
  -webkit-appearance:none;
  width:14px;height:14px;margin-top:-5px;
  border-radius:50%;background:var(--accent);border:0;
}}
input[type=range]::-moz-range-track{{height:4px;background:#4b4b52;border-radius:2px;}}
input[type=range]::-moz-range-thumb{{width:14px;height:14px;border:0;border-radius:50%;background:var(--accent);}}
input[type=color]{{
  width:36px;height:26px;padding:0;
  border:1px solid var(--line);
  border-radius:6px;
  background:#2a2a2e;
  cursor:pointer;
}}

/* ---------- 右侧信息区 ---------- */
.side{{
  min-height:0;
  display:flex;
  flex-direction:column;
  gap:12px;
  overflow-y:auto;
  padding-bottom:2px;
}}
.cover{{
  flex:0 0 auto;
  display:flex;
  align-items:center;
  justify-content:center;
  padding:12px;
  min-height:120px;
  background:var(--panel);
  border:1px solid var(--line);
  border-radius:12px;
}}
.cover img{{
  display:block;
  max-width:100%;
  max-height:34dvh;
  border-radius:8px;
}}
.filename{{
  font-size:15px;
  line-height:1.45;
  word-break:break-all;
  color:var(--text);
}}
.filename.empty{{color:var(--muted);}}

button{{
  font:inherit;
  color:var(--text);
  background:var(--panel2);
  border:1px solid var(--line);
  border-radius:10px;
  padding:10px 14px;
  cursor:pointer;
}}
button:hover{{background:#45454b;}}
button:active{{transform:translateY(1px);}}

.controls{{
  margin-top:auto;
  display:flex;
  flex-direction:column;
  gap:10px;
  padding:12px;
  background:var(--panel);
  border:1px solid var(--line);
  border-radius:12px;
}}
.ctrl-main{{display:flex;align-items:center;justify-content:center;gap:14px;}}
.ctrl-main button{{width:46px;height:46px;padding:0;font-size:15px;border-radius:50%;}}
#toggle{{
  width:58px;height:58px;
  font-size:18px;
  background:var(--accent);
  color:#1e1e22;
  border:0;
}}
.seek-row,.vol-row{{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--muted);}}
.seek-row input,.vol-row input{{flex:1 1 auto;width:auto;}}
.vol-row input{{max-width:120px;}}

/* ---------- 播放列表抽屉 ---------- */
.drawer{{
  position:fixed;
  top:0;right:0;bottom:0;
  z-index:20;
  width:360px;
  max-width:88vw;
  display:flex;
  flex-direction:column;
  background:#2f2f34;
  border-left:1px solid var(--line);
  transform:translateX(103%);
  transition:transform .24s ease;
}}
.drawer.open{{transform:translateX(0);}}
.drawer-head{{
  flex:0 0 auto;
  display:flex;
  align-items:center;
  justify-content:space-between;
  padding:12px 14px;
  border-bottom:1px solid var(--line);
  font-size:14px;
  color:var(--muted);
}}
.drawer-head button{{padding:6px 10px;border-radius:8px;}}
.drawer-list{{flex:1 1 auto;overflow-y:auto;padding:8px;}}
.file{{
  display:block;
  width:100%;
  text-align:left;
  padding:10px 12px;
  margin-bottom:4px;
  background:transparent;
  border:0;
  border-radius:8px;
  font-size:14px;
  white-space:nowrap;
  overflow:hidden;
  text-overflow:ellipsis;
}}
.file:hover{{background:#3a3a41;}}
.file.active{{
  background:#3b4442;
  color:#fff;
  box-shadow:inset 3px 0 0 var(--accent);
}}
.drawer-empty{{padding:16px;color:var(--muted);font-size:14px;}}
.backdrop{{
  position:fixed;
  inset:0;
  z-index:15;
  background:rgba(0,0,0,.45);
  opacity:0;
  pointer-events:none;
  transition:opacity .24s ease;
}}
.backdrop.show{{opacity:1;pointer-events:auto;}}

/* ---------- 底部折叠调试面板 ---------- */
.debug{{
  flex:0 0 auto;
  margin:14px;
  background:var(--panel);
  border:1px solid var(--line);
  border-radius:10px;
  font-size:12px;
  color:var(--muted);
}}
.debug summary{{
  padding:9px 14px;
  cursor:pointer;
  list-style:none;
}}
.debug summary::-webkit-details-marker{{display:none;}}
.debug summary::before{{content:"▸ ";}}
.debug[open] summary::before{{content:"▾ ";}}
.debug pre{{
  margin:0;
  padding:0 14px 12px;
  max-height:180px;
  overflow:auto;
  white-space:pre-wrap;
  line-height:1.55;
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}}

#player{{display:none;}}

/* ---------- 手机：可视化置顶，其余往下排 ---------- */
@media (max-width:860px){{
  body{{height:auto;min-height:100dvh;display:block;}}
  .app{{
    display:flex;
    flex-direction:column;
    padding:12px 12px 0;
    gap:10px;
  }}
  .stage{{
    flex:none;
    height:34vh;
    min-height:180px;
  }}
  .tune{{padding:9px 12px;gap:8px 12px;font-size:12px;}}
  .tune input[type=range]{{width:76px;}}
  .tune .hint{{font-size:11px;}}
  .side{{overflow:visible;gap:8px;}}
  .cover{{padding:9px;min-height:auto;}}
  .cover img{{max-height:42vw;}}
  .filename{{font-size:14px;}}
  .controls{{padding:10px;gap:8px;}}
  .drawer{{
    top:auto;
    left:0;right:0;bottom:0;
    width:auto;
    max-width:none;
    height:auto;
    max-height:70vh;
    border-left:0;
    border-top:1px solid var(--line);
    border-radius:14px 14px 0 0;
    transform:translateY(103%);
  }}
  .drawer.open{{transform:translateY(0);}}
  .debug{{margin:12px;}}
}}
</style>
</head>
<body>

<div class="app">
  <section class="stage">
    <canvas id="viz"></canvas>
    <div class="tune">
      <label>平滑
        <input id="smooth" type="range" min="0" max="100" step="1" value="45">
        <span class="val" id="smoothVal">45</span>
      </label>
      <span class="hint">FFT 256 · 15 bars 固定</span>
      <label>界面色
        <input id="theme" type="color" value="#4fd1c5">
      </label>
    </div>
  </section>

  <aside class="side">
    <div class="cover" id="cover"></div>
    <div class="filename empty" id="filename">未选择曲目</div>
    <button id="playlistBtn" type="button">播放列表 (0)</button>

    <div class="controls">
      <div class="ctrl-main">
        <button id="prev" type="button" title="上一曲">⏮</button>
        <button id="toggle" type="button" title="播放/暂停">▶</button>
        <button id="next" type="button" title="下一曲">⏭</button>
      </div>
      <div class="seek-row">
        <span id="cur">0:00</span>
        <input id="seek" type="range" min="0" max="1000" step="1" value="0">
        <span id="dur">0:00</span>
      </div>
      <div class="vol-row">
        <span>音量</span>
        <input id="vol" type="range" min="0" max="100" step="1" value="100">
      </div>
    </div>
  </aside>
</div>

<div class="drawer" id="drawer">
  <div class="drawer-head">
    <span>播放列表</span>
    <button id="closeDrawer" type="button" title="关闭">✕</button>
  </div>
  <div class="drawer-list" id="filelist"></div>
</div>
<div class="backdrop" id="backdrop"></div>

<details class="debug">
  <summary>调试输出</summary>
  <pre id="debug"></pre>
</details>

<audio id="player"></audio>

<!-- 封面解析库改为本地文件:同目录下的 music-metadata.js(全量打包,暴露全局 MusicMetadata) -->
<script src="/{META_JS}"></script>

<script type="module">
const {{ parseBlob, selectCover }} = window.MusicMetadata;
if (!parseBlob) {{
  console.error('[错误] 没能加载 {META_JS}，请确认它和 MUSIC.py 放在同一目录');
}}

const player = document.getElementById('player');
const coverBox = document.getElementById('cover');
const nameBox = document.getElementById('filename');
const fileListDiv = document.getElementById('filelist');
const debugPre = document.getElementById('debug');
const canvas = document.getElementById('viz');
const g = canvas.getContext('2d');
const smoothInput = document.getElementById('smooth');
const smoothVal = document.getElementById('smoothVal');
const themeInput = document.getElementById('theme');
const toggleBtn = document.getElementById('toggle');
const prevBtn = document.getElementById('prev');
const nextBtn = document.getElementById('next');
const seekInput = document.getElementById('seek');
const curTime = document.getElementById('cur');
const durTime = document.getElementById('dur');
const volInput = document.getElementById('vol');
const playlistBtn = document.getElementById('playlistBtn');
const drawer = document.getElementById('drawer');
const backdrop = document.getElementById('backdrop');
const closeDrawerBtn = document.getElementById('closeDrawer');

const BAR_COUNT = 15;          // 贴图里就 15 格，锁定
const FFT_SIZE = 256;          // 锁定，不再开放设置
const SPRITE_SRC = '/{BARS_PNG}';

let debugInfo = [];
let currentAbortController = null;
let currentIndex = -1;
let files = [];
let lastObjectUrl = null;

let audioCtx = null;
let analyser = null;
let sourceNode = null;
let freqData = null;
let levels = new Float32Array(BAR_COUNT);

let viewW = 0;
let viewH = 0;

function log(msg) {{
  debugInfo.push(msg);
  flushDebug();
}}

function flushDebug() {{
  let out = '音频目录: {MUSIC_DIR}\\n';
  out += '音频文件: ' + files.length + ' 个\\n';
  out += '──────────────────────────\\n';
  out += debugInfo.join('\\n');
  debugPre.textContent = out;
}}

/* ---------- 图片贴图 ---------- */
const sprite = new Image();
let spriteReady = false;
let cellW = 0;
let cellH = 0;
let bars = [];          // 每格内柱子的实际内容范围，含起点 x 与宽度 w
let barCuts = [];       // 每根柱子的积木块分界高度，用来整块点亮

// 贴图是等宽格子，但每根柱子只占中间一部分，加载后量一次真实宽度，排布时按真实宽度贴紧
function measureCells() {{
  const c = document.createElement('canvas');
  c.width = sprite.naturalWidth;
  c.height = sprite.naturalHeight;
  const cx = c.getContext('2d', {{ willReadFrequently: true }});
  cx.drawImage(sprite, 0, 0);
  let data = null;
  try {{
    data = cx.getImageData(0, 0, c.width, c.height).data;
  }} catch (err) {{
    log('[提示] 量不出贴图边界，按等宽格子处理: ' + err.message);
  }}

  bars = [];
  barCuts = [];
  for (let i = 0; i < BAR_COUNT; i++) {{
    const from = Math.round(i * cellW);
    const to = Math.round((i + 1) * cellW);
    if (!data) {{
      bars.push({{ x: from, w: to - from }});
      barCuts.push([0, cellH]);
      continue;
    }}
    let minX = to;
    let maxX = from;
    const rowOn = new Uint8Array(cellH);
    for (let y = 0; y < cellH; y++) {{
      for (let x = from; x < to; x++) {{
        if (data[(y * c.width + x) * 4 + 3] > 12) {{
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          rowOn[y] = 1;
        }}
      }}
    }}
    if (maxX < minX) bars.push({{ x: from, w: to - from }});
    else bars.push({{ x: minX, w: maxX - minX + 1 }});

    // 逐行亮度翻转处就是积木块的上下边，收集成切分点
    const cuts = [0];
    for (let y = 1; y < cellH; y++) {{
      if (rowOn[y] !== rowOn[y - 1]) cuts.push(y);
    }}
    if (cuts[cuts.length - 1] !== cellH) cuts.push(cellH);
    barCuts.push(cuts);
  }}
}}

// 把高度吸附到最近的积木块边界，整块亮/灭
function snapCut(index, h) {{
  const cuts = barCuts[index];
  if (!cuts || cuts.length < 2) return h;
  let lo = 0;
  let hi = cuts.length - 1;
  while (lo < hi) {{
    const mid = (lo + hi + 1) >> 1;
    if (cuts[mid] <= h) lo = mid; else hi = mid - 1;
  }}
  const cur = cuts[lo];
  const next = cuts[lo + 1];
  if (next !== undefined && (next - h) < (h - cur)) return next;
  return cur;
}}

sprite.onload = () => {{
  cellW = sprite.naturalWidth / BAR_COUNT;
  cellH = sprite.naturalHeight;
  measureCells();
  spriteReady = true;
  const total = bars.reduce((sum, b) => sum + b.w, 0);
  log('[资源] 图片柱已加载 ' + sprite.naturalWidth + 'x' + sprite.naturalHeight
      + '，' + BAR_COUNT + ' 格，柱子实际总宽 ' + total + 'px');
}};
sprite.onerror = () => {{
  log('[错误] 读不到 /{BARS_PNG}，请把它和 MUSIC.py 放在同一目录');
}};
sprite.src = SPRITE_SRC;

/* ---------- 封面 ---------- */
function setCover(url, isObjectUrl) {{
  coverBox.innerHTML = '';
  const img = document.createElement('img');
  img.src = url;
  img.alt = '封面';
  coverBox.appendChild(img);
  if (lastObjectUrl && lastObjectUrl !== url) {{
    URL.revokeObjectURL(lastObjectUrl);
    lastObjectUrl = null;
  }}
  if (isObjectUrl) lastObjectUrl = url;
}}

function showDefault() {{
  setCover('/default/No-Cover.webp', false);
}}

/* ---------- WebAudioAPI 可视化 ---------- */
function ensureAudio() {{
  if (audioCtx) {{
    if (audioCtx.state === 'suspended') audioCtx.resume();
    return;
  }}
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) {{
    log('[警告] 当前浏览器不支持 WebAudioAPI，无法可视化');
    return;
  }}
  audioCtx = new AC();
  sourceNode = audioCtx.createMediaElementSource(player);
  analyser = audioCtx.createAnalyser();
  analyser.fftSize = FFT_SIZE;
  analyser.smoothingTimeConstant = 0.5;
  sourceNode.connect(analyser);
  analyser.connect(audioCtx.destination);
  freqData = new Uint8Array(analyser.frequencyBinCount);
  log('[音频] AudioContext 已建立，fftSize=' + analyser.fftSize + '（' + freqData.length + ' 个分箱）');
}}

smoothInput.addEventListener('input', () => {{
  smoothVal.textContent = smoothInput.value;
}});

themeInput.addEventListener('input', () => {{
  document.documentElement.style.setProperty('--accent', themeInput.value);
}});

function resizeCanvas() {{
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  viewW = Math.max(1, rect.width);
  viewH = Math.max(1, rect.height);
  canvas.width = Math.round(viewW * dpr);
  canvas.height = Math.round(viewH * dpr);
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
}}

function draw() {{
  requestAnimationFrame(draw);
  if (!viewW || !viewH) return;

  g.clearRect(0, 0, viewW, viewH);

  // 平滑越高 → 跟随越慢；越低 → 跟着鼓点窜
  const smooth = Number(smoothInput.value) / 100;
  const rise = 0.90 - smooth * 0.82;
  const fall = 0.55 - smooth * 0.50;

  if (analyser && freqData) {{
    analyser.getByteFrequencyData(freqData);
    const usable = Math.max(BAR_COUNT, Math.floor(freqData.length * 0.75));
    const per = usable / BAR_COUNT;
    for (let i = 0; i < BAR_COUNT; i++) {{
      const from = Math.floor(i * per);
      const to = Math.max(from + 1, Math.floor((i + 1) * per));
      let peak = 0;
      for (let k = from; k < to; k++) {{
        if (freqData[k] > peak) peak = freqData[k];
      }}
      const target = Math.pow(peak / 255, 1.15);
      levels[i] += (target - levels[i]) * (target > levels[i] ? rise : fall);
      if (levels[i] < 0.004) levels[i] = 0;
    }}
  }} else {{
    for (let i = 0; i < BAR_COUNT; i++) levels[i] += (0 - levels[i]) * fall;
  }}

  if (!spriteReady || bars.length !== BAR_COUNT) {{
    g.fillStyle = 'rgba(255,255,255,0.07)';
    g.fillRect(0, viewH - 2, viewW, 2);
    return;
  }}

  // 按柱子真实宽度贴紧排布，整体等比缩放，积木块不变形
  const totalW = bars.reduce((sum, b) => sum + b.w, 0);
  const scale = Math.min((viewW * 0.98) / totalW, (viewH * 0.94) / cellH);
  const maxH = cellH * scale;
  let penX = (viewW - totalW * scale) / 2;

  for (let i = 0; i < BAR_COUNT; i++) {{
    const bar = bars[i];
    const drawW = bar.w * scale;
    const lvl = levels[i];
    if (lvl > 0) {{
      const cut = snapCut(i, cellH * lvl);
      if (cut > 0) {{
        const destH = maxH * (cut / cellH);
        g.drawImage(sprite,
          bar.x, cellH - cut, bar.w, cut,
          penX, viewH - destH, drawW, destH);
      }}
    }}
    penX += drawW;
  }}
}}

new ResizeObserver(resizeCanvas).observe(canvas);
window.addEventListener('resize', resizeCanvas);
resizeCanvas();
requestAnimationFrame(draw);

/* ---------- 播放 ---------- */
function highlightActive() {{
  const items = fileListDiv.querySelectorAll('.file');
  items.forEach((el, i) => {{
    el.classList.toggle('active', i === currentIndex);
  }});
}}

function playFile(path) {{
  // 中断旧请求
  if (currentAbortController) {{
    currentAbortController.abort();
    currentAbortController = null;
  }}

  // 清除音频源
  player.pause();
  player.removeAttribute('src');
  player.load();

  const fileName = decodeURIComponent(path.substring(path.lastIndexOf('/') + 1));
  nameBox.textContent = fileName;
  nameBox.title = fileName;
  nameBox.classList.remove('empty');
  showDefault();
  highlightActive();

  ensureAudio();

  // 创建新的 AbortController
  currentAbortController = new AbortController();

  // 先做一次fetch触发服务器响应，然后设置音频源
  fetch(path, {{ signal: currentAbortController.signal }})
    .then(response => {{
      if (!response.ok) {{
        log('[错误] 加载音频失败: HTTP ' + response.status);
        return;
      }}
      player.src = path;
      player.load();
      const p = player.play();
      if (p && p.catch) {{
        p.catch(err => console.warn('播放请求被服务器抛弃，变成滚木了:', err));
      }}

      // 获取封面
      response.clone().blob()
        .then(blob => parseBlob(blob))
        .then(meta => {{
          const pic = meta.common.picture && meta.common.picture[0];
          if (pic) {{
            const url = URL.createObjectURL(new Blob([pic.data], {{ type: pic.format }}));
            setCover(url, true);
          }} else {{
            showDefault();
          }}
        }})
        .catch(err => {{
          log('[提示] 未能读取内嵌封面: ' + err.message);
          showDefault();
        }});
    }})
    .catch(err => {{
      if (err.name !== 'AbortError') {{
        log('[错误] 加载失败: ' + err.message);
        showDefault();
      }}
    }});
}}

function playByIndex(index) {{
  if (files.length === 0) return;
  if (currentIndex < 0) {{
    currentIndex = 0;
  }} else {{
    currentIndex = (index + files.length) % files.length;
  }}
  playFile(files[currentIndex].path);
}}

function togglePlay() {{
  ensureAudio();
  if (!player.getAttribute('src')) {{
    playByIndex(currentIndex < 0 ? 0 : currentIndex);
    return;
  }}
  if (player.paused) {{
    const p = player.play();
    if (p && p.catch) p.catch(err => console.warn('播放请求被服务器抛弃，变成滚木了:', err));
  }} else {{
    player.pause();
  }}
}}

prevBtn.addEventListener('click', () => playByIndex(currentIndex - 1));
nextBtn.addEventListener('click', () => playByIndex(currentIndex + 1));
toggleBtn.addEventListener('click', togglePlay);

player.addEventListener('play', () => {{
  toggleBtn.textContent = '❚❚';
  ensureAudio();
}});
player.addEventListener('pause', () => {{ toggleBtn.textContent = '▶'; }});
player.addEventListener('ended', () => {{ toggleBtn.textContent = '▶'; }});
player.addEventListener('error', () => log('[错误] 音频元素报错: ' + (player.error && player.error.code)));

function fmtTime(sec) {{
  if (!isFinite(sec) || sec < 0) return '0:00';
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return m + ':' + String(s).padStart(2, '0');
}}

player.addEventListener('timeupdate', () => {{
  const dur = player.duration;
  curTime.textContent = fmtTime(player.currentTime);
  if (isFinite(dur) && dur > 0) {{
    durTime.textContent = fmtTime(dur);
    seekInput.value = String(Math.round((player.currentTime / dur) * 1000));
  }}
}});

player.addEventListener('loadedmetadata', () => {{
  durTime.textContent = fmtTime(player.duration);
}});

seekInput.addEventListener('input', () => {{
  const dur = player.duration;
  if (isFinite(dur) && dur > 0) {{
    player.currentTime = (Number(seekInput.value) / 1000) * dur;
  }}
}});

volInput.addEventListener('input', () => {{
  player.volume = Number(volInput.value) / 100;
}});

/* ---------- 播放列表抽屉 ---------- */
function openDrawer() {{
  drawer.classList.add('open');
  backdrop.classList.add('show');
}}

function closeDrawer() {{
  drawer.classList.remove('open');
  backdrop.classList.remove('show');
}}

playlistBtn.addEventListener('click', openDrawer);
closeDrawerBtn.addEventListener('click', closeDrawer);
backdrop.addEventListener('click', closeDrawer);

window.addEventListener('keydown', (e) => {{
  if (e.key === 'Escape') closeDrawer();
  const tag = e.target.tagName;
  if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
  if (e.code === 'Space') {{
    e.preventDefault();
    togglePlay();
  }} else if (e.code === 'ArrowRight') {{
    playByIndex(currentIndex + 1);
  }} else if (e.code === 'ArrowLeft') {{
    playByIndex(currentIndex - 1);
  }}
}});

/* ---------- 文件列表 ---------- */
async function loadFileList() {{
  try {{
    const response = await fetch('/api/list');
    if (!response.ok) {{
      log('[错误] 获取文件列表失败: HTTP ' + response.status);
      return [];
    }}
    const data = await response.json();
    return data;
  }} catch (err) {{
    log('[错误] 获取文件列表失败: ' + err.message);
    return [];
  }}
}}

function renderList() {{
  fileListDiv.innerHTML = '';

  if (files.length === 0) {{
    const empty = document.createElement('div');
    empty.className = 'drawer-empty';
    empty.textContent = '未找到音频文件';
    fileListDiv.appendChild(empty);
  }}

  files.forEach((file, i) => {{
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'file';
    btn.textContent = file.name;
    btn.title = file.name;
    if (i === currentIndex) btn.classList.add('active');
    btn.addEventListener('click', () => {{
      currentIndex = i;
      playFile(file.path);
      closeDrawer();
    }});
    fileListDiv.appendChild(btn);
  }});

  playlistBtn.textContent = '播放列表 (' + files.length + ')';
}}

(async () => {{
  showDefault();
  log('正在通过API获取文件列表...');

  files = await loadFileList();
  renderList();

  if (files.length === 0) {{
    log('未找到任何音频文件');
  }} else {{
    log('找到 ' + files.length + ' 个音频文件');
  }}
  flushDebug();
}})();
</script>

</body>
</html>'''


class MusicStreamingHandler(SimpleHTTPRequestHandler):
    AUDIO_EXTS = {'.mp3', '.flac', '.ogg', '.wav'}

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Range')
        self.end_headers()

    def translate_path(self, path):
        if path.startswith('/api/'):
            return path

        path = path.split('?', 1)[0]
        path = path.split('#', 1)[0]
        path = urllib.parse.unquote(path)
        path = os.path.normpath(path)

        words = [w for w in path.split('/') if w]

        if words and words[0] == 'my-music':
            rel_path = '/'.join(words[1:])
            result = os.path.join(MUSIC_DIR, rel_path)
            return result

        return os.path.join(os.getcwd(), path.lstrip('/'))

    def scan_directory(self, dir_path, max_depth=5):
        audio_files = []

        print(f'[扫描] 开始扫描目录: {dir_path}')
        print(f'[扫描] 目录是否存在: {os.path.exists(dir_path)}')

        if not os.path.exists(dir_path):
            print(f'[扫描] 目录不存在！')
            return audio_files

        try:
            top_entries = os.listdir(dir_path)
            print(f'[扫描] 顶层目录内容 ({len(top_entries)} 项):')
            for e in top_entries[:20]:
                full = os.path.join(dir_path, e)
                etype = '目录' if os.path.isdir(full) else '文件'
                print(f'  [{etype}] {e}')
            if len(top_entries) > 20:
                print(f'  ... 还有 {len(top_entries) - 20} 项')
        except Exception as e:
            print(f'[扫描] 列出目录失败: {e}')

        def _scan(current_path, depth):
            if depth > max_depth:
                return

            try:
                entries = os.listdir(current_path)
                print(f'[扫描] {"  " * depth}进入目录: {current_path} (depth={depth}, {len(entries)}项)')
                for entry in sorted(entries):
                    full_path = os.path.join(current_path, entry)

                    if os.path.isdir(full_path):
                        _scan(full_path, depth + 1)
                    elif os.path.isfile(full_path):
                        _, ext = os.path.splitext(entry.lower())
                        if ext in self.AUDIO_EXTS:
                            rel_path = os.path.relpath(full_path, MUSIC_DIR)
                            rel_path = rel_path.replace('\\\\', '/')
                            audio_files.append({
                                'name': entry,
                                'path': '/my-music/' + rel_path
                            })
                            print(f'[扫描] {"  " * depth}发现音频: {entry} -> /my-music/{rel_path}')
                        else:
                            print(f'[扫描] {"  " * depth}跳过文件(扩展名不符): {entry} (ext={ext})')
            except PermissionError:
                print(f'[扫描] {"  " * depth}权限不足: {current_path}')
            except Exception as e:
                print(f'[扫描] {"  " * depth}扫描目录出错 {current_path}: {e}')

        _scan(dir_path, 0)
        print(f'[扫描] 扫描完成，共找到 {len(audio_files)} 个音频文件')
        return audio_files

    def do_GET(self):
        try:
            parsed_path = urllib.parse.urlparse(self.path)
            path = parsed_path.path

            if path == '/' or path == '/index.html' or path == '/music-player.html':
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(HTML_PAGE.encode('utf-8'))
                return

            if path == '/api/list':
                files = self.scan_directory(MUSIC_DIR)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(files).encode('utf-8'))
                return

            if path.startswith('/default/') or path == '/' + BARS_PNG:
                file_path = os.path.join(os.getcwd(), path.lstrip('/'))
                if os.path.isfile(file_path):
                    self.send_response(200)
                    self.send_header('Content-Type', self.guess_type(file_path))
                    self.send_header('Content-Length', str(os.path.getsize(file_path)))
                    self.send_header('Cache-Control', 'public, max-age=86400')
                    self.send_header('Pragma', 'cache')
                    self.send_header('Expires', 'Thu, 01 Dec 2026 16:00:00 GMT')
                    self.send_header('Accept-Ranges', 'bytes')
                    self.end_headers()
                    with open(file_path, 'rb') as f:
                        self.copyfile(f, self.wfile)
                    return
                else:
                    self.send_error(404)
                    return

            if path == '/' + META_JS:
                file_path = os.path.join(os.getcwd(), META_JS)
                if os.path.isfile(file_path):
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/javascript; charset=utf-8')
                    self.send_header('Content-Length', str(os.path.getsize(file_path)))
                    self.send_header('Cache-Control', 'public, max-age=86400')
                    self.send_header('Pragma', 'cache')
                    self.send_header('Expires', 'Thu, 01 Dec 2026 16:00:00 GMT')
                    self.end_headers()
                    with open(file_path, 'rb') as f:
                        self.copyfile(f, self.wfile)
                else:
                    print(f'[错误] 缺少 {META_JS}，请把它和 {os.path.basename(__file__)} 放在同一目录')
                    self.send_error(404, f'Missing {META_JS}')
                return

            if path == '/favicon.ico':
                self.send_response(302)
                self.send_header('Location', '/default/favicon.ico')
                self.end_headers()
                return

            file_path = self.translate_path(self.path)
            range_header = self.headers.get('Range')

            if os.path.isdir(file_path):
                try:
                    super().do_GET()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
                return

            if os.path.isfile(file_path) and range_header:
                try:
                    file_size = os.path.getsize(file_path)

                    range_match = re.match(r'bytes=(\d+)-(\d*)', range_header)
                    if not range_match:
                        self.send_response(200)
                        self.send_header('Content-Type', self.guess_type(file_path))
                        self.send_header('Content-Length', str(file_size))
                        self.end_headers()
                        with open(file_path, 'rb') as f:
                            self.copyfile(f, self.wfile)
                        return

                    start = int(range_match.group(1))
                    end_str = range_match.group(2)

                    chunk_size = max(131072, file_size // 30)

                    if end_str:
                        end = min(int(end_str), file_size - 1)
                    else:
                        end = min(start + chunk_size - 1, file_size - 1)

                    if start >= file_size or end >= file_size or start > end:
                        self.send_response(416)
                        self.send_header('Content-Range', f'bytes */{file_size}')
                        self.end_headers()
                        return

                    content_length = end - start + 1

                    self.send_response(206)
                    self.send_header('Content-Type', self.guess_type(file_path))
                    self.send_header('Content-Range', f'bytes {start}-{end}/{file_size}')
                    self.send_header('Content-Length', str(content_length))
                    self.end_headers()

                    with open(file_path, 'rb') as f:
                        f.seek(start)
                        remaining = content_length
                        while remaining > 0:
                            try:
                                read_size = min(102400, remaining)
                                data = f.read(read_size)
                                if not data:
                                    break
                                self.wfile.write(data)
                                remaining -= len(data)
                            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                                return
                    return

                except Exception as e:
                    print(f'处理Range请求出错: {e}')
                    self.send_error(500, f'Server Error: {str(e)}')
                    return

            if os.path.isfile(file_path):
                try:
                    self.send_response(200)
                    self.send_header('Content-Type', self.guess_type(file_path))
                    self.send_header('Content-Length', str(os.path.getsize(file_path)))
                    self.end_headers()
                    with open(file_path, 'rb') as f:
                        self.copyfile(f, self.wfile)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
                return

            try:
                super().do_GET()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

if __name__ == '__main__':
    port = 55556

    server = ThreadingHTTPServer(('0.0.0.0', port), MusicStreamingHandler)
    print(f'Server Start')
    print(f'http://0.0.0.0:{port}')
    print(f'Server directory:{os.getcwd()}')
    print(f'Music dir: {MUSIC_DIR}')

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nSERVER STOP!!')
        server.server_close()
