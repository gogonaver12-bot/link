/* JARVIS · LINK 모바일 앱 — 데이터: ../data/dashboard.json / 명령: GitHub Actions 실행 */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const store = {
  get(k, d = "") { try { return localStorage.getItem(k) ?? d; } catch { return d; } },
  set(k, v) { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch { /* 저장 불가 환경 */ } },
};

const guessRepo = () => {
  const host = location.hostname.match(/^([\w-]+)\.github\.io$/);
  const seg = location.pathname.split("/").filter(Boolean)[0];
  return host && seg ? `${host[1]}/${seg}` : "gogonaver12-bot/link";
};
let REPO = guessRepo();
let D = null;          // dashboard.json
let SERVICES = [], PCT = {};  // PCT: jarvis/pc_tasks.json (폰 → PC 원격 대기열)     // data/services.json — 더보기 '모든 서비스'
let bizFilter = "all";
let handoffFilter = "all", uploadFilter = "all", uploadChannel = "all";
let UPQ = { items: [] }, UPCH = [], UPCHSTATUS = {};
const UP_PENDING = new (class extends Map {  // 방금 보낸 업로드: 앱을 새로 열어도 기억해 두 번 보내기·같은 시각 예약을 막음
  keep() { try { localStorage.setItem("up_pending", JSON.stringify([...this])); } catch { /* 저장 불가 */ } }
  set(k, v) { super.set(k, v); this.keep?.(); return this; }
  delete(k) { const r = super.delete(k); this.keep?.(); return r; }
})();
try { for (const [k, v] of JSON.parse(localStorage.getItem("up_pending") || "[]")) if (Date.now() - v.at < 30 * 60 * 1000) UP_PENDING.set(k, v); } catch { /* 깨진 값 무시 */ }
let REFRESH_ERRORS = [], HANDOFF = null, refreshSeq = 0, PC_READ_FAILED = false;  // data/upload_queue.json · data/upload_channels.json (영상 올리기 대기열)

const NAMES = { anthropic: "Claude", gemini: "Gemini", groq: "Groq", cerebras: "Cerebras", nvidia: "NVIDIA", openrouter: "OpenRouter", mistral: "Mistral",
  ollama: "Ollama", openai: "ChatGPT", deepseek: "DeepSeek", xai: "Grok", qwen: "Qwen", moonshot: "Kimi", together: "Together",
  upstage: "Upstage Solar", clova: "HyperCLOVA X", perplexity: "Perplexity", meta: "Meta AI (Llama)" };
const STATUS = { active: "진행중", candidate: "후보", killed: "탈락" };
const ACTION = { scale: "확장", upgrade: "개선", kill: "탈락", watch: "관찰" };
const CRIT = { demand: "수요", low_competition: "낮은 경쟁", low_cost: "낮은 비용", speed_to_revenue: "수익 속도", scalability: "확장성", low_risk: "낮은 위험" };
const usd = (n) => "$" + Number(n || 0).toLocaleString("en-US", { maximumFractionDigits: n < 10 ? 2 : 0 });
const ago = (iso) => {
  if (!iso) return "";
  const m = Math.round((Date.now() - new Date(iso)) / 60000);
  return m < 1 ? "방금" : m < 60 ? `${m}분 전` : m < 1440 ? `${Math.round(m / 60)}시간 전` : `${Math.round(m / 1440)}일 전`;
};
const q = (s) => '"' + String(s).replace(/["\\]/g, "\\$&") + '"';  // 명령 인자 따옴표 처리(shlex 호환)
const hue = (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);

/* ───────── 선 아이콘 (이모지 대신 한 가지 스타일로 통일) ───────── */
const ICON = {
  home: '<path d="M3 11 12 4l9 7"/><path d="M5 10v10h14V10"/>',
  film: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 5v14M17 5v14M3 9h4M3 15h4M17 9h4M17 15h4"/>',
  play: '<rect x="5" y="2" width="14" height="20" rx="3"/><path d="m10 9 5 3-5 3z"/>',
  story: '<path d="M4 5h11a3 3 0 0 1 3 3v11H7a3 3 0 0 1-3-3z"/><path d="M18 8h2v11a2 2 0 0 1-2 2"/><path d="M8 9h6M8 13h6"/>',
  brief: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>',
  cart: '<path d="M3 4h2l2.4 11h10.2L20 8H6.2"/><circle cx="9" cy="19" r="1.4"/><circle cx="17" cy="19" r="1.4"/>',
  flow: '<circle cx="5" cy="6" r="2.5"/><circle cx="19" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M7.5 6h9M6 8.3l4.8 7.5M18 8.3l-4.8 7.5"/>',
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  team: '<circle cx="9" cy="8" r="3.2"/><path d="M3 20a6 6 0 0 1 12 0"/><path d="M16 4.5a3 3 0 0 1 0 6M18 20a5 5 0 0 0-3-4.6"/>',
  doc: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
  pc: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="m11 12 9-9M17 6l3 3M14 9l2 2"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
  refresh: '<path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6"/>',
  bolt: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  trend: '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
  money: '<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M6 9.5v5M18 9.5v5"/>',
  inbox: '<path d="M3 13h5l1.5 3h5L16 13h5"/><path d="M5 5h14l2 8v6H3v-6z"/>',
  music: '<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  pen: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
  news: '<rect x="3" y="4" width="15" height="16" rx="2"/><path d="M18 8h3v10a2 2 0 0 1-2 2M7 8h7M7 12h7M7 16h4"/>',
  dna: '<path d="M7 3c0 6 10 6 10 12M17 3c0 6-10 6-10 12M7 21c0-2 1-3 2-4M17 21c0-2-1-3-2-4"/><path d="M8.5 7h7M8.5 13h7"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 16v4h16v-4"/>',
  check: '<path d="m5 12 4.5 4.5L19 7"/>',
  alert: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17.5v.5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  box: '<path d="m3 7 9-4 9 4-9 4z"/><path d="M3 7v10l9 4 9-4V7M12 11v10"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  ext: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v6H4V6h6"/>',
  chev: '<path d="m9 6 6 6-6 6"/>',
  pulse: '<path d="M3 12h4l2-6 4 12 2-6h6"/>',
  fac: '<path d="M3 21V10l6 4v-4l6 4V4h6v17z"/><path d="M7 17h2M12 17h2M17 17h2"/>',
  cloud: '<path d="M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 19.5 10 4 4 0 0 1 18 18z"/>',
};
const EMOJI = /[\u{1F000}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{2712}\u{2714}-\u{2716}\u{2718}-\u{27BF}\u{2B50}\u{FE0F}\u{200D}]\s?/gu;
const unemoji = (h) => String(h).replace(EMOJI, "");  // 화면에 그릴 때만 이모지 빼기 (데이터·복사 원문은 그대로)
const I = (n, cls = "") => `<svg class="i ${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICON[n] || ICON.grid}</svg>`;

/* ───────── 화면 구성: 그룹(왼쪽 메뉴 / 아래 탭) → 페이지 ───────── */
const GROUPS = [
  { id: "home", name: "홈", icon: "home", pages: [["home", "홈", "home"]] },
  { id: "video", name: "영상", icon: "film", pages: [["channels", "채널 관리", "trend"], ["make", "영상 만들기", "film"], ["story", "드라마 만들기", "story"], ["upload", "영상 올리기", "upload"], ["videos", "영상 보기", "play"]] },
  { id: "biz", name: "사업", icon: "money", pages: [["biz", "사업 아이디어", "brief"], ["sales", "판매·주문", "cart"]] },
  { id: "work", name: "AI·작업", icon: "cpu", pages: [["handoff", "작업 인계", "flow"], ["ai", "AI 연결", "cpu"], ["team", "AI 팀", "team"], ["pipes", "자동 작업", "flow"], ["pc", "PC 작업", "pc"], ["reports", "결과 보고서", "doc"]] },
  { id: "more", name: "더보기", icon: "grid", hub: true, pages: [["more", "더보기", "grid"], ["services", "바로가기", "link"]] },
];
const MORE_DESC = { ai: "어떤 AI가 연결됐는지 · 비용", team: "일하는 AI 팀 점수", reports: "매일 쌓이는 결과물", pc: "집 PC에 일 시키기", services: "다른 앱·페이지 모음" };
const PAGE = {}; GROUPS.forEach((g) => g.pages.forEach(([id, name, icon]) => { PAGE[id] = { id, name, icon, group: g }; }));
const ALIAS = {};
const groupLanding = g => { const last=store.get("last_"+g.id); return g.hub ? g.pages[0][0] : g.pages.some(([id])=>id===last) ? last : g.pages[0][0]; };
const pageOf = (hash) => { const h = (hash || "#home").replace(/^#/, ""); if (h.startsWith("report=")) return PAGE.reports; return PAGE[ALIAS[h] || h] || PAGE.home; };

/* ───────── 안전한 마크다운 렌더러 (HTML 전부 이스케이프 후 변환) ───────── */
function md(src) {
  const inline = (t) => esc(t)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
    .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
    .replace(/(^|\s)(https?:\/\/[^\s<]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
  const out = []; let list = null, code = null, table = null;
  const flush = () => { if (list) { out.push(`<${list.t}>${list.items.join("")}</${list.t}>`); list = null; }
    if (table) { out.push(`<table>${table.join("")}</table>`); table = null; } };
  for (const line of String(src).split("\n")) {
    if (line.startsWith("```")) { if (code) { out.push(`<pre><code>${esc(code.join("\n"))}</code></pre>`); code = null; } else { flush(); code = []; } continue; }
    if (code) { code.push(line); continue; }
    let m;
    if ((m = line.match(/^(#{1,3})\s+(.*)/))) { flush(); out.push(`<h${m[1].length}>${inline(m[2])}</h${m[1].length}>`); }
    else if ((m = line.match(/^\s*[-*]\s+(.*)/)) || (m = line.match(/^\s*\d+[.)]\s+(.*)/))) {
      const t = /^\s*\d/.test(line) ? "ol" : "ul";
      if (table) flush();
      if (!list || list.t !== t) { flush(); list = { t, items: [] }; }
      list.items.push(`<li>${inline(m[1])}</li>`);
    } else if (/^\s*\|.*\|\s*$/.test(line)) {
      if (list) flush();
      if (/^\s*\|[\s:|-]+\|\s*$/.test(line)) continue;
      table = table || [];
      const cells = line.trim().slice(1, -1).split("|").map((c) => inline(c.trim()));
      const tag = table.length ? "td" : "th";
      table.push(`<tr>${cells.map((c) => `<${tag}>${c}</${tag}>`).join("")}</tr>`);
    } else if ((m = line.match(/^>\s?(.*)/))) { flush(); out.push(`<blockquote>${inline(m[1])}</blockquote>`); }
    else if (!line.trim()) flush();
    else { flush(); out.push(`<p>${inline(line)}</p>`); }
  }
  if (code) out.push(`<pre><code>${esc(code.join("\n"))}</code></pre>`);
  flush();
  return out.join("");
}

/* ───────── 데이터 ───────── */
const APP_V = 32;  // mother/dashboard.py APP_VERSION 과 같게
async function forceUpdate() {  // 옛 앱 화면이 남아 있을 때: 캐시·서비스워커 지우고 새로 받기
  try { for (const r of (await navigator.serviceWorker?.getRegistrations?.()) || []) await r.unregister(); } catch { /* 무시 */ }
  try { for (const k of await caches.keys()) if(k.startsWith("jarvis-v")) await caches.delete(k); } catch { /* 무시 */ }
  location.replace(location.pathname + "?v=" + Date.now() + location.hash);
}
async function fetchText(path) {
  const remote = `https://raw.githubusercontent.com/${REPO}/main/${path}?t=${Date.now()}`, local = `../${path}?t=${Date.now()}`;
  const urls = /^(127\.0\.0\.1|localhost)$/.test(location.hostname) ? [local,remote] : [remote,local];
  for (const u of urls) {
    try { const r = await fetch(u, { cache: "no-store", signal: AbortSignal.timeout?.(10000) }); if (r.ok) return await r.text(); } catch { /* 다음 주소 시도 */ }
  }
  throw new Error("불러오기 실패");
}
async function fetchHandoff() {
  const r = await fetch(`https://raw.githubusercontent.com/${REPO}/handoff/handoff/state.json?t=${Date.now()}`, {cache: "no-store", signal: AbortSignal.timeout?.(10000)});
  if (!r.ok) throw new Error("인계 상태 불러오기 실패");
  const j = await r.json();
  if (!j || typeof j.jobs !== "object" || !j.jobs) throw new Error("인계 상태 형식 오류");
  return j;
}
async function load(silent) {
  const seq = ++refreshSeq;
  const refresh=$("#refreshBtn"); refresh?.setAttribute("aria-busy","true");
  const read = async (path, valid) => {
    const data = JSON.parse(await fetchText(path));
    if (!valid(data)) throw new Error("데이터 형식 오류");
    return data;
  };
  const jobs = [
    ["대시보드", read("data/dashboard.json", x => x && Array.isArray(x.errors) && Array.isArray(x.providers)), x => { D = x; if (x.repo) REPO = x.repo; }],
    ["서비스", read("data/services.json", Array.isArray), x => { SERVICES = x; }],
    ["PC 작업", read("jarvis/pc_tasks.json", x => x && typeof x === "object"), x => { PCT = x; }],
    ["영상 대기열", read("data/upload_queue.json", x => x && Array.isArray(x.items)), x => { UPQ = x; }],
    ["채널 목록", read("data/upload_channels.json", x => x && Array.isArray(x.channels)), x => { UPCH = x.channels; }],
    ["채널 연결 상태", read("data/upload_channel_status.json", x => x && typeof x === "object" && !Array.isArray(x)), x => { UPCHSTATUS = x; }],
    ["", read("data/channel_plan.json", x => x && x.channels), x => { CPLAN = x; }],   // 이름 없는 셋은 아직 없을 수 있어 실패로 알리지 않음
    ["", read("data/video_notes.json", x => x && typeof x === "object"), x => { VNOTES = x; }],
    ["", read("data/video_comments.json", x => x && Array.isArray(x.items)), x => { VCOMMENTS = x.items; }],
    ["AI 인계", fetchHandoff(), x => { HANDOFF = x; }]
  ];
  const results = await Promise.allSettled(jobs.map(j => j[1]));
  if (seq !== refreshSeq) return;
  refresh?.removeAttribute("aria-busy");
  REFRESH_ERRORS = [];
  results.forEach((r, i) => {
    if (jobs[i][0] === "PC 작업") PC_READ_FAILED = r.status !== "fulfilled";
    if (r.status === "fulfilled") jobs[i][2](r.value);
    else if (jobs[i][0] && jobs[i][0] !== "PC 작업") REFRESH_ERRORS.push(jobs[i][0]);
  });
  // 새 결과가 기록되기 전에는 방금 보낸 영상의 중복 요청을 막는다.
  for (const i of UPQ.items || []) { const p=UP_PENDING.get(i.id); if(!p)continue;
    if(i.status==="uploaded" || (i.attempted_at && Date.parse(i.attempted_at)>=p.at-1000 && ["failed","uploaded","check"].includes(i.status))) UP_PENDING.delete(i.id);
    else if(Date.now()-p.at<30*60*1000) {i.status="uploading";i.channel=p.channel;}
    else UP_PENDING.delete(i.id);
  }
  if (!D) D = {empty: true};
  $("#company").textContent = D.company || "LINK AI Company";
  if (!silent) toast(REFRESH_ERRORS.length ? "일부 갱신 실패 · 기존 데이터 유지" : "최신 데이터로 갱신했어요");
  render();
}
/* ───────── GitHub 실행 (PC 프로그램에서 열면 이 PC에서 바로 실행) ───────── */
const token = () => store.get("gh_token");
if (location.hash.startsWith("#pckey=")) { try { sessionStorage.setItem("pckey", location.hash.slice(7)); } catch { /* 저장 불가 */ } history.replaceState(null, "", "#home"); }
const pcKey = () => { try { return sessionStorage.getItem("pckey") || ""; } catch { return ""; } };
const PC = () => /^(127\.0\.0\.1|localhost)$/.test(location.hostname) && !!pcKey();
async function pcApi(path, body) {
  const r = await fetch(path, { method: body ? "POST" : "GET", headers: { "X-Jarvis-Key": pcKey(), "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json();
}
async function pcRun(path, body, label) {  // PC 실행: 진행 카드는 그대로, 끝나면 결과 시트
  try {
    const { id } = await pcApi(path, { ...body, label });
    closeSheet();
    RUN = { status: "in_progress", label, started: Date.now(), steps: [] }; render();
    toast(`${label} — 이 PC에서 실행 중`);
    for (;;) {
      await new Promise((r) => setTimeout(r, 3000));
      const j = await pcApi(`/api/job?id=${id}`);
      if (j.status === "done" || j.status === "error" || j.status === "unknown") {
        RUN = { ...RUN, status: "completed", conclusion: j.status === "done" ? "success" : "failure", ended: Date.now() }; paintRun();
        openSheet(`<h3>${esc(label)} · ${j.status === "done" ? "완료" : "실패"}</h3><pre class="wrap" style="white-space:pre-wrap;max-height:60vh;overflow:auto">${esc(j.result || "")}</pre>`);
        setTimeout(() => load(true), 1500);
        return;
      }
    }
  } catch (e) { toast("PC 실행 실패 — JARVIS.bat 창이 켜져 있는지 확인해 주세요"); }
}
async function gh(path, opts = {}) {
  const r = await fetch("https://api.github.com" + path, { ...opts, headers: {
    Accept: "application/vnd.github+json", Authorization: "Bearer " + token(), "X-GitHub-Api-Version": "2022-11-28",
    ...(opts.body ? { "Content-Type": "application/json" } : {}) } });
  if (!r.ok) throw new Error(`${r.status} ${(await r.text()).slice(0, 100)}`);
  const t = r.status === 204 ? "" : await r.text();
  return t ? JSON.parse(t) : null;
}
/* ───────── 폰에서 키(Secrets) 넣기: 폰에서 암호화(sealed box) → GitHub에 바로 저장. 저장소·채팅엔 안 남음 ───────── */
let SECRETS = null;  // 등록된 Secret 이름 → 날짜 (값은 GitHub도 안 보여 줌)
const loadJs = (src) => new Promise((ok, no) => { if (document.querySelector(`script[src="${src}"]`)) return ok();
  const el = document.createElement("script"); el.src = src; el.onload = ok; el.onerror = no; document.head.appendChild(el); });
async function refreshSecrets() {
  if (!token()) return;
  try { const j = await gh(`/repos/${REPO}/actions/secrets?per_page=100`); SECRETS = Object.fromEntries(j.secrets.map((x) => [x.name, x.updated_at])); }
  catch { SECRETS = null; }
}
async function putSecret(name, value) {
  await loadJs("vendor/nacl-fast.min.js"); await loadJs("vendor/blake2b.js");
  const pk = await gh(`/repos/${REPO}/actions/secrets/public-key`);
  const rpk = Uint8Array.from(atob(pk.key), (c) => c.charCodeAt(0)), eph = nacl.box.keyPair();
  const nonce = blake2b(new Uint8Array([...eph.publicKey, ...rpk]), null, 24);
  const box = nacl.box(new TextEncoder().encode(value), nonce, rpk, eph.secretKey);
  const sealed = new Uint8Array([...eph.publicKey, ...box]);
  let bin = ""; sealed.forEach((b) => { bin += String.fromCharCode(b); });
  await gh(`/repos/${REPO}/actions/secrets/${name}`, { method: "PUT", body: JSON.stringify({ encrypted_value: btoa(bin), key_id: pk.key_id }) });
}
const secretSheet = (name) => `<h3>${esc(name)} 넣기</h3><p class="sub" style="margin:0">발급받은 키를 붙여넣고 저장 — 폰에서 암호화돼 GitHub 금고(Secrets)에 바로 들어가요</p>
  <div class="field"><input id="secVal" type="password" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="여기에 키 붙여넣기"></div>
  <button class="btn" id="secBtn" data-name="${esc(name)}" style="width:100%">저장</button>
  <p class="note">앞뒤 공백·줄바꿈은 자동으로 지워요. 키 값은 이 화면 밖(채팅·메모·저장소)에 남지 않아요.</p>`;
const secretPermSheet = () => `<h3>토큰에 '키 넣기' 권한이 필요해요</h3><ol class="steps-ol">
  <li><a target="_blank" rel="noopener" href="https://github.com/settings/personal-access-tokens">내 토큰 목록</a> → 앱에 넣은 토큰 → <b>Edit</b></li>
  <li>Repository permissions → <b>Secrets</b> → <b>Read and write</b> → 저장</li>
  <li>다시 저장 누르기 (토큰은 그대로 써도 돼요)</li></ol>
  <p class="sub">또는 <a target="_blank" rel="noopener" href="https://github.com/${esc(REPO)}/settings/secrets/actions/new">GitHub 화면에서 직접 넣기</a></p>`;
async function saveSecret(name) {
  const v = ($("#secVal").value || "").replace(/^\s+|\s+$/g, "").replace(/^["']|["']$/g, "");
  if (v.length < 8) return toast("키가 너무 짧아요 — 다시 붙여넣어 주세요");
  if (/\s/.test(v)) return toast("키 중간에 공백이 있어요 — 키만 다시 복사해 주세요");
  if (!token()) return openSheet(noTokenSheet(""));
  $("#secBtn").disabled = true; $("#secBtn").textContent = "암호화해서 저장 중…";
  try {
    await putSecret(name, v);
    await refreshSecrets();
    openSheet(`<h3>${esc(name)} 저장됨</h3><p class="sub">다음 실행부터 바로 써요. 제대로 되는지 바로 확인해 볼까요?</p>
      <button class="btn" data-cmd="ai check" data-label="연결 점검" style="width:100%">연결 점검</button>
      <button class="btn ghost" data-open="keys" style="width:100%;margin-top:8px">다른 키 넣기</button>`);
  } catch (e) {
    const c = String(e.message).slice(0, 3);
    if (c === "403" || c === "404") return openSheet(secretPermSheet());
    if (c === "401") return openSheet(tokenFixSheet("401"));
    toast("저장 실패 — 잠시 후 다시 해 주세요"); $("#secBtn").disabled = false; $("#secBtn").textContent = "저장";
  }
}
async function dispatch(command = "daily", goal = "", label = "") {
  const text = goal || command;
  if (PC()) return pcRun("/api/run", { command, goal }, label || cmdName(command));
  if (!token()) {
    try { await navigator.clipboard.writeText(text); } catch { /* 복사 불가 */ }
    openSheet(noTokenSheet(text));
    return;
  }
  try {
    const request_id = globalThis.crypto?.randomUUID?.() || `j-${Date.now()}-${Math.random().toString(36).slice(2,12)}`;
    await gh(`/repos/${REPO}/actions/workflows/mother.yml/dispatches`, { method: "POST",
      body: JSON.stringify({ ref: "main", inputs: { command, goal, request_id } }) });
    closeSheet();
    store.set("last_run", JSON.stringify({ label: label || cmdName(command), cmd: command, ts: Date.now(), request_id }));
    RUN = { status: "queued", label: label || cmdName(command), started: Date.now(), steps: [] }; render();
    toast(`${label || "명령"} 실행 시작 — 진행률은 위에서 실시간으로 보여요`);
    setTimeout(pollRun, 4000);
  } catch (e) {
    openSheet(tokenFixSheet(String(e.message).slice(0, 3)));
  }
}
let polling = 0, RUN = null, PIN = null;
const EXPECT = [[/클로드 코드/, 900], [/주문/, 150], [/스토리|다음 화/, 600], [/영상|shorts/, 330], [/일일|daily/, 1200], [/테스트|토너먼트|test/, 240], [/사업 발굴|scout/, 420], [/파이프라인/, 300]];
const STEPNAME = { "Set up job": "준비", "Run actions/checkout@v4": "코드 받기", "Run actions/setup-python@v5": "파이썬 준비",
  "Run pip install -r requirements.txt": "도구 설치", "install ffmpeg (숏츠 영상 제작용)": "영상 도구 설치", run: "AI 작업 중", "save results": "결과 저장", "export dashboard": "앱 데이터 갱신" };
function runCard() {
  if (!RUN) return "";
  const done = RUN.status === "completed", ok = RUN.conclusion === "success";
  const exp = (EXPECT.find(([re]) => re.test(RUN.label || "")) || [0, 300])[1];
  const sec = Math.max(0, ((RUN.ended || Date.now()) - RUN.started) / 1000);
  const pct = done && ok ? 100 : Math.min(95, Math.round(sec / exp * 100));
  const mmss = (s) => `${Math.floor(s / 60)}분 ${String(Math.floor(s % 60)).padStart(2, "0")}초`;
  const steps = (RUN.steps || []).filter((s) => STEPNAME[s.name] || s.conclusion === "failure");
  const badStep = steps.find(st => st.conclusion === "failure");
  return `<div class="card run-card ${done ? (ok ? "ok" : "bad") : ""}"><div class="row" style="padding:0">
    <span class="dot ${done ? (ok ? "" : "bad") : "warn"}"></span><div class="grow"><div class="t">${esc(RUN.label || "실행")} · ${done ? (ok ? "완료" : "실패") : RUN.status === "queued" ? "대기 중" : RUN.status === "unknown" ? "상태 확인 실패" : "진행 중"}</div>
    <div class="m">${mmss(sec)} 경과${done ? "" : ` · 보통 ${Math.round(exp / 60)}분`}</div></div><b class="pct">${done && !ok ? "실패" : RUN.status === "unknown" ? "미확인" : pct+"%"}</b></div>
    <div class="bar run"><i style="width:${pct}%"></i></div>
    ${steps.length ? `<div class="run-steps">${steps.map((s) => `<span class="${s.status === "completed" ? (s.conclusion === "success" || s.conclusion === "skipped" ? "on" : "bad") : s.status === "in_progress" ? "now" : ""}">${esc(STEPNAME[s.name] || s.name)}</span>`).join("")}</div>` : ""}
    ${done && !ok ? `<div class="note">실패 단계: ${esc(badStep ? STEPNAME[badStep.name] || badStep.name : "실행 기록에서 확인")} · 제작과 결과 저장은 별개예요.</div>${RUN.url ? `<a class="btn small ghost" href="${esc(RUN.url)}" target="_blank" rel="noopener">실행 로그 열기</a>` : ""}` : ""}
    ${done && ok ? `<button class="btn small ghost" style="margin-top:10px" data-go="${/영상/.test(RUN.label) ? "#videos" : "#home"}">${/영상/.test(RUN.label) ? "만든 영상 보기" : "결과 보기"}</button>` : ""}</div>`;
}
function paintRun() { const el = $("#runbox"); if (el) el.innerHTML = runCard(); }
setInterval(() => { if (RUN && RUN.status !== "completed") paintRun(); }, 1000);
async function pollRun() {
  if (polling) return;
  const chip = $("#runchip");
  for (polling = 1; polling < 80; polling++) {
    try {
      const j = await gh(`/repos/${REPO}/actions/workflows/mother.yml/runs?per_page=15`);
      const last = JSON.parse(store.get("last_run") || "{}");
      const pending = last.ts && Date.now() - last.ts < 7200000;
      const matches = pending ? j.workflow_runs.filter(x => x.event === "workflow_dispatch" && (last.request_id ? x.display_title === "JARVIS " + last.request_id : new Date(x.created_at).getTime() >= last.ts - 10000 && new Date(x.created_at).getTime() <= last.ts + 180000)) : [];
      const run = RUN?.runId ? j.workflow_runs.find(x => x.id === RUN.runId) : pending ? (matches.length === 1 ? matches[0] : null) : j.workflow_runs[0];
      if (!run) {
        if (!pending) break;
        await new Promise(r=>setTimeout(r,15000)); continue;
      }
      const mine = pending && matches.length === 1 && matches[0].id === run.id;
      if (!mine && run.status === "completed" && polling === 1 && Date.now() - new Date(run.updated_at) > 600000) break;  // 오래전에 끝난 실행은 표시 안 함
      let steps = [];
      try { steps = ((await gh(`/repos/${REPO}/actions/runs/${run.id}/jobs`)).jobs[0] || {}).steps || []; } catch { /* 단계 정보 없음 */ }
      RUN = { status: run.status, conclusion: run.conclusion, label: mine ? last.label : run.event === "schedule" ? "일일 자동운영" : "자동 실행",
              started: new Date(run.run_started_at || run.created_at).getTime(), ended: run.status === "completed" ? new Date(run.updated_at).getTime() : 0, steps, runId: run.id, url: run.html_url };
      paintRun();
      chip.hidden = false;
      if (run.status !== "completed") { chip.className = "runchip"; chip.textContent = run.status === "queued" ? "대기 중" : "실행 중…"; }
      else {
        const ok = run.conclusion === "success";
        chip.className = "runchip " + (ok ? "ok" : "bad");
        chip.textContent = ok ? "완료" : "실패";
        toast(ok ? "완료! 결과를 불러오는 중…" : "실행 실패 — 실패 단계와 기록을 확인해 주세요");
        if (mine) store.set("last_run", "");
        setTimeout(() => load(true), 1500);
        const finishedId = run.id;
        setTimeout(() => { if (RUN?.runId === finishedId) { chip.hidden = true; RUN = null; paintRun(); } }, 180000);
        break;
      }
    } catch {
      if (RUN) { RUN.status = "unknown"; paintRun(); }
      chip.hidden = false; chip.className = "runchip bad"; chip.textContent = "상태 확인 실패";
      break;
    }
    await new Promise((r) => setTimeout(r, 15000));
  }
  polling = 0;
}

/* ───────── 공통 UI ───────── */
function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 3200);
}
let sheetReturnFocus=null;
function openSheet(html) { const sheet=$("#sheet"); if(sheet.hidden) sheetReturnFocus=document.activeElement; $("#sheetBody").innerHTML=html; sheet.hidden=false; document.body.style.overflow="hidden"; sheet.querySelector(".sheet-card").scrollTop=0; sheet.querySelector(".sheet-x").focus({preventScroll:true}); }
function closeSheet() { const sheet=$("#sheet"); if(sheet.hidden) return; sheet.hidden=true; document.body.style.overflow=""; if(sheetReturnFocus?.isConnected)sheetReturnFocus.focus({preventScroll:true}); sheetReturnFocus=null; }
const empty = (icon, title, text, btn) => `<div class="card empty"><div class="big">${I(icon || "inbox")}</div><b>${title}</b>${text}
  ${btn ? `<div style="margin-top:14px"><button class="btn small" ${btn.attr}>${btn.label}</button></div>` : ""}</div>`;

/* ───────── 화면: 홈 ───────── */
function ringSvg(pct, label) {
  const r = 54, c = 2 * Math.PI * r, v = Math.min(1, Math.max(0, pct || 0));
  const color = v > .9 ? "var(--bad)" : v > .7 ? "var(--warn)" : "var(--accent)";
  return `<svg viewBox="0 0 140 140" role="img" aria-label="오늘 AI 비용 ${Math.round(v * 100)}%">
    <circle cx="70" cy="70" r="${r}" stroke="var(--track)" stroke-width="9"/>
    <circle cx="70" cy="70" r="${r}" stroke="${color}" stroke-width="9" stroke-linecap="round"
      stroke-dasharray="${c * v} ${c}" transform="rotate(-90 70 70)"/>
    <text class="val" x="70" y="71" text-anchor="middle">${esc(label)}</text>
    <text class="cap" x="70" y="90" text-anchor="middle">오늘 AI 비용 ${Math.round(v * 100)}%</text></svg>`;
}
function viewHome() {
  if (D.empty) return `<h1 class="page">오늘 자비스</h1><div class="card alert"><b>대시보드를 불러오지 못했어요</b><p class="m">영상 대기열과 인계 상태는 독립적으로 조회할 수 있습니다.</p><div class="btns"><button class="btn" data-go="#upload">영상 대기열</button><button class="btn ghost" data-go="#handoff">AI 작업 인계</button></div></div>`;
  const b = D.budget, money = D.money, act = D.ideas.filter((i) => i.status === "active");
  const scored = D.team.filter((t) => t.avg != null);
  const teamAvg = scored.length ? (scored.reduce((a, t) => a + t.avg, 0) / scored.length).toFixed(1) : "–";
  const errs = D.errors.length, conn = D.providers.filter((p) => p.connected).length;
  const failed = (UPQ.items || []).filter(it => ["failed","check"].includes(it.status)).length;
  const handoffIssues = Object.values(HANDOFF?.jobs || {}).filter(v => ["failed","blocked"].includes(v.status)).length;
  const wait = (UPQ.items || []).filter((i) => ["ready", "failed", "check"].includes(i.status)).length;
  const now = new Date(), pick = hubTodo();
  const todo = [
    failed ? `<button class="todo tap" type="button" data-go="#upload"><span class="dot bad"></span><div class="grow"><b>영상 업로드 오류 ${failed}건</b><span>원인 확인 · 이미 만든 영상은 그대로</span></div>${I("chev", "chev")}</button>` : "",
    handoffIssues ? `<button class="todo tap" type="button" data-go="#handoff"><span class="dot bad"></span><div class="grow"><b>AI 인계 실패·차단 ${handoffIssues}건</b><span>인계 상태 및 작업 담당 확인</span></div>${I("chev", "chev")}</button>` : "",
    pick ? `<button class="todo tap" type="button" data-go="#channels"><span class="dot warn"></span><div class="grow"><b>오늘 확인할 영상 ${pick}편</b><span>채널마다 한 편씩 골라 뒀어요</span></div>${I("chev", "chev")}</button>` : "",
    errs ? `<button class="todo tap" type="button" data-errlog="0"><span class="dot bad"></span><div class="grow"><b>작업 오류 ${errs}건 — 원인 확인</b><span class="clamp1">${esc(D.errors[0].msg || D.errors[0].error)}</span></div>${I("chev", "chev")}</button>` : "",
    D.progress && D.progress.blocker ? `<button class="todo tap" type="button" ${{ google: 'data-open="google"', scout: 'data-open="scout"', log: 'data-open="log"' }[D.progress.action] || 'data-go="#biz"'}><span class="dot warn"></span><div class="grow"><b>막힌 곳이 있어요</b><span class="clamp1">${esc(D.progress.blocker)}</span></div>${I("chev", "chev")}</button>` : "",
  ].join("");
  const big = (attr, icon, t, m) => `<button class="bigbtn" ${attr}><span class="ico">${I(icon)}</span><span class="action-txt"><b>${t}</b><small>${m}</small></span>${I("chev", "action-arrow")}</button>`;
  return `<div class="home-heading"><div><h1 class="page">오늘 자비스</h1><p class="sub">${now.toLocaleDateString("ko-KR", { month: "long", day: "numeric", weekday: "long" })} · ${ago(D.updated)} 갱신</p></div><button class="btn ghost small home-refresh" data-reload="1">${I("refresh")} 갱신</button></div>
  <div id="runbox">${runCard()}</div>
  <div class="card status-card home-status"><span class="dot big ${errs || failed || handoffIssues ? "bad" : REFRESH_ERRORS.length ? "warn" : conn ? "" : "warn"}"></span>
    <div class="grow"><b>${errs || failed || handoffIssues || REFRESH_ERRORS.length ? "확인이 필요한 작업이 있어요" : conn ? "현재 기록에 오류가 없어요" : "AI 키를 연결해 주세요"}</b><span>AI ${conn}개 연결 기록 · 오늘 비용 ${usd(b.today)} / ${usd(b.daily)}</span></div>
    <a class="status-link" href="#ai" aria-label="AI 연결 상세 보기">${I("chev")}</a></div>
  <div class="kpis home-kpis">
    <div class="card kpi"><div class="lbl">${I("money")} 총매출</div><div class="num">${usd(money.revenue)}</div></div>
    <div class="card kpi"><div class="lbl">${I("trend")} 순이익</div><div class="num ${money.profit >= 0 ? "pos" : "neg"}">${usd(money.profit)}</div></div>
    <a class="card kpi tap" href="#biz"><div class="lbl">${I("brief")} 진행 중인 사업</div><div class="num">${act.length}<small>/ ${D.ideas.length}개</small></div></a>
    <a class="card kpi tap" href="#team"><div class="lbl">${I("team")} AI 팀 점수</div><div class="num">${teamAvg}<small>/ 10</small></div></a>
  </div>
  <div class="home-layout">
    <section class="home-priority"><div class="section-title"><h2>지금 확인할 것</h2></div>
    ${todo ? `<div class="card todo-card">${todo}</div>` : `<div class="card priority-empty"><span class="ico">${I(REFRESH_ERRORS.length ? "alert" : "check")}</span><div class="grow"><b>${REFRESH_ERRORS.length ? "상태 확인 필요" : "현재 확인할 알림이 없어요"}</b><div class="m wrap">${REFRESH_ERRORS.length ? "일부 데이터 조회 실패 · 새로고침해 주세요." : "새로운 업로드 대기나 오류가 여기에 표시됩니다."}</div></div></div>`}</section>
    <section class="home-actions"><div class="section-title"><h2>빠른 실행</h2><button data-palette="1">모든 명령 ${I("chev")}</button></div>
      <div class="bigs">
      ${big('data-open="cmd"', "bolt", "명령 내리기", "AI에게 할 일 맡기기")}
      ${big('data-go="#make"', "film", "영상 만들기", "쇼츠·다큐·공포/뉴스")}
      ${big('data-go="#story"', "story", "드라마 만들기", "회차형 AI 드라마")}
      ${big('data-go="#channels"', "trend", "채널 관리", pick ? `오늘 확인할 영상 ${pick}편` : "올리기 · 성적 · 댓글")}
      ${big('data-go="#videos"', "play", "영상 보기", "아직 안 올린 영상")}
      ${big('data-go="#handoff"', "flow", "AI 작업 인계", "Claude 중단 시 이어받기")}
      ${big('data-go="#pc"', "pc", "PC 영상공장", "렌더·원격 실행")}
      ${big('data-open="log"', "money", "매출 기록", "번 돈·쓴 돈 적기")}
      </div>
    </section>
    <section class="home-reports"><div class="section-title"><h2>최근 결과 보고서</h2><a href="#reports">전체 보기 ${I("chev")}</a></div>
    ${D.reports.length ? `<div class="card">${D.reports.slice(0, 3).map(reportRow).join("")}</div>` : empty("doc", "보고서가 아직 없어요", "하루 자동 운영을 실행하면 매일 쌓여요")}</section>
  </div>
  <details class="more-box"><summary>자세히 보기 <span>진행 단계 · 다른 실행 버튼 · 최근 활동 · 트렌드</span></summary>
  ${D.progress ? `<div class="card"><div class="t">진행 단계</div>
    <div class="steps">${D.progress.steps.map((st, k) => `<div class="step ${st.done ? "on" : ""}"><b>${st.done ? "✓" : k + 1}</b><span>${esc(st.name)}</span><small>${k === 4 ? usd(st.n) : st.n}</small></div>`).join("")}</div></div>` : ""}
  <div class="section-title"><h2>다른 실행 버튼</h2><button data-palette="1">모든 명령 찾기</button></div>
  <div class="quick">
    <button class="qbtn" data-cmd="daily" data-label="일일 자동운영"><span class="ico">${I("gear")}</span>하루 자동 운영</button>
    <button class="qbtn" data-open="scout"><span class="ico">${I("search")}</span>새 사업 찾기</button>
    <button class="qbtn" data-cmd="biz review" data-label="ROI 리뷰"><span class="ico">${I("chart")}</span>수익 점검</button>
    <button class="qbtn" data-cmd="agent upgrade" data-label="팀 업그레이드"><span class="ico">${I("dna")}</span>AI 팀 개선</button>
    <button class="qbtn" data-cmd="jobs" data-label="작업큐 처리"><span class="ico">${I("inbox")}</span>쌓인 일 처리</button>
    <button class="qbtn" data-go="#pc"><span class="ico">${I("pc")}</span>내 PC로 보내기</button>
  </div>
  ${(D.commands || []).length ? `<div class="section-title"><h2>최근 명령 결과</h2></div><div class="card">${D.commands.slice(0, 4).map(cmdRow).join("")}</div>` : ""}
  ${D.runs.length ? `<div class="section-title"><h2>최근 활동</h2></div><div class="card">${D.runs.slice(0, 5).map((r) => `
    <div class="row"><div class="avatar" style="--h:${hue(r.agent)}">${esc(r.agent[0].toUpperCase())}</div>
    <div class="grow"><div class="t">${esc(r.task)}</div><div class="m">${esc(r.agent)} · ${esc(r.model || "실패")} · ${ago(r.ts)}</div></div></div>`).join("")}</div>` : ""}
  ${(D.news || []).length ? `<div class="section-title"><h2>오늘의 트렌드</h2></div><div class="card">${D.news.slice(0, 8).map((n) => `
    <div class="row"><span class="pill ${n.category === "trend" ? "accent" : ""}">${esc(n.source.startsWith("구글 트렌드 ") ? n.source.slice(7) : n.source.split(" ")[0])}</span>
    <div class="grow"><a class="t" style="display:block;color:var(--fg)" href="${/^https?:\/\//.test(n.url) ? esc(n.url) : "#"}" target="_blank" rel="noopener noreferrer">${esc(n.title)}</a></div></div>`).join("")}</div>` : ""}
  </details>`;
}

/* ───────── 외부 AI 작업기: 비공개 저장소를 통해 사용자 지시·결과만 공유 ───────── */
const bridgeAgents={muse:"Meta Muse",claude:"Claude Code",codex:"Codex",copilot:"GitHub Copilot"};
const bridgeChannels={general:"공통 작업",beatmachine:"비트머신",blocksull:"블록sull",beatscience:"Bit Science",bodyscience:"몸 상식 과학"};
function bridgeSheet() {
  const repo=store.get("agent_bridge_repo","");
  return '<h3>외부 AI 작업기</h3><p class="note">뮤즈·클로드·코덱스·코파일럿의 작업 대기열입니다. 원격 API 직접 실행이 아니며, 각 AI에서 최초 연결과 작업 수락이 필요합니다.</p>'+
    '<div class="field"><label>비공개 GitHub 저장소</label><input id="bridgeRepo" placeholder="owner/private-repo" autocomplete="off" value="'+esc(repo)+'"></div>'+
    '<div class="btns"><button class="btn" id="bridgeVerify">저장소 연결 확인</button><button class="btn ghost" id="bridgeList">작업 조회</button></div>'+
    '<div id="bridgeStatus" class="m" aria-live="polite">연결 여부는 확인 버튼으로 검증합니다. 기존 JARVIS 토큰에 해당 비공개 저장소 Contents 읽기·쓰기 권한이 필요해요.</div>'+
    '<div class="field"><label>작업 담당 AI</label><select id="bridgeAgent">'+Object.entries(bridgeAgents).map(([k,v])=>'<option value="'+k+'">'+esc(v)+'</option>').join("")+'</select></div>'+
    '<div class="field"><label>채널</label><select id="bridgeChannel">'+Object.entries(bridgeChannels).map(([k,v])=>'<option value="'+k+'">'+esc(v)+'</option>').join("")+'</select></div>'+
    '<button class="btn ghost" id="bridgeSetup">AI 연결 지침 복사</button><textarea id="bridgePrompt" rows="4" readonly hidden></textarea>'+
    '<div class="btns"><a class="btn ghost" href="https://muse.ai/" target="_blank" rel="noopener">Muse 열기</a><a class="btn ghost" href="https://claude.ai/" target="_blank" rel="noopener">Claude 열기</a><a class="btn ghost" href="https://chatgpt.com/" target="_blank" rel="noopener">ChatGPT 열기</a><a class="btn ghost" href="https://github.com/copilot" target="_blank" rel="noopener">Copilot 열기</a></div>'+
    '<div class="field"><label>AI에게 맡길 작업</label><textarea id="bridgeTask" rows="4" maxlength="4000" placeholder="예: 승인된 채널 성장 지침을 읽고 비트머신 영상 3편의 구독 전환 실험안과 테스트 기준을 작성"></textarea></div>'+
    '<p class="note">저장소가 비공개인지 매번 검사합니다. 키·비밀번호·개인정보는 넣지 마세요. 등록은 실행 완료가 아니며 결제, 게시, 삭제, main 병합은 별도 승인입니다.</p>'+
    '<button class="btn" id="bridgeSend">승인한 이 작업 등록</button><div id="bridgeJobs" style="margin-top:12px"></div>';
}
async function bridgeAction(action) {
  const status=$("#bridgeStatus"), repoInput=$("#bridgeRepo");
  if(!status || !repoInput) return;
  const buttons=["bridgeVerify","bridgeList","bridgeSend","bridgeSetup"].map(id=>$("#"+id)).filter(Boolean);
  for(const b of buttons)b.disabled=true;
  try {
    const B=window.JarvisAgentBridge;
    if(!B)throw Error("앱 새 버전을 받아 주세요.");
    const repo=B.repoName(repoInput.value), agent=$("#bridgeAgent").value;
    if(action==="setup") {
      const prompt=B.setupPrompt(repo,agent), field=$("#bridgePrompt");
      field.hidden=false;field.value=prompt;
      try{await navigator.clipboard.writeText(prompt);status.textContent="연결 지침을 복사했어요. 선택한 AI에서 직접 붙여넣고 권한을 승인하세요.";}
      catch{status.textContent="아래 연결 지침을 직접 복사하세요.";}
      return;
    }
    if(!token())throw Error("자비스 설정에서 GitHub 토큰을 먼저 연결하세요.");
    const api=B.client(gh,repo);
    if(action==="verify") {
      const branch=await api.verify(true);store.set("agent_bridge_repo",repo);
      status.textContent="비공개 대기열 접근 확인 ("+branch+"). 외부 AI 실행 권한은 아직 별도 확인이 필요합니다.";
    } else if(action==="send") {
      const taskInput=$("#bridgeTask"), task=taskInput.value, channel=$("#bridgeChannel").value;
      const j=await api.enqueue({agent,channel,task});store.set("agent_bridge_repo",repo);
      if(taskInput.isConnected)taskInput.value="";else toast("작업 대기열 등록 완료 · AI 수락 대기");status.textContent="대기열 등록 완료: "+j.id+" · AI 수락 대기 (실행 완료 아님)";
    } else if(action==="list") {
      const items=await api.list();store.set("agent_bridge_repo",repo);
      const label={queued:"AI 수락 대기",claimed:"작업 중",done:"결과 등록",blocked:"승인·연결 필요",failed:"실패",unreadable:"확인 불가"};
      const list=$("#bridgeJobs");
      if(list)list.innerHTML=items.length?items.map(j=>'<div class="card"><b>'+esc(bridgeAgents[j.agent]||j.agent||"")+' · '+esc(bridgeChannels[j.channel]||j.channel||"")+'</b><div class="m">'+esc(label[j.status]||j.status)+' · '+esc(j.id)+'</div><p class="wrap">'+esc(j.task)+'</p>'+(j.result?'<details><summary>결과 보기</summary><p class="wrap" style="white-space:pre-wrap">'+esc(j.result)+'</p></details>':"")+'</div>').join(""):'<p class="m">등록된 작업이 없습니다.</p>';
      status.textContent="최근 작업 "+items.length+"건 조회 완료.";
    }
  } catch(e) {
    const m=String(e.message||"");
    status.textContent=/^(401|403|404)\b/.test(m)?"GitHub 저장소 또는 토큰 권한을 확인하세요. 작업이 등록되었다고 가정하지 않습니다.":m.slice(0,180);
  } finally{for(const b of buttons)b.disabled=false;}
}
document.addEventListener("click",e=>{
  const t=e.target.closest("button");if(!t)return;
  if(t.id==="bridgeOpen"){openSheet(bridgeSheet());return;}
  const action={bridgeVerify:"verify",bridgeList:"list",bridgeSend:"send",bridgeSetup:"setup"}[t.id];
  if(action)bridgeAction(action);
});

/* ───────── 화면: 더보기 (큰 타일 메뉴) ───────── */
function viewHandoff() {
  const j = HANDOFF;
  const jobs = j ? Object.entries(j.jobs || {}) : [];
  const stats = {done: 0, taken: 0, failed: 0, todo: 0, blocked: 0, unreviewed: 0};
  jobs.forEach(([,v]) => { stats[v.status] = (stats[v.status] || 0) + 1; });
  const label = {done:"검수 완료", taken:"인계 완료", failed:"실패", todo:"대기", blocked:"연결 차단", unreviewed:"검수 대기"};
  const order = {failed:0,blocked:1,unreviewed:2,todo:3,taken:4,done:5};
  const visible = jobs.filter(([,v]) => handoffFilter === "all" || v.status === handoffFilter).sort((a,b)=>(order[a[1].status]??6)-(order[b[1].status]??6));
  return `<h1 class="page">AI 작업 인계</h1><p class="sub">기존 Claude 작업 상태와 외부 AI 대기열을 따로 관리해요.</p>
  <div class="card bridge-panel"><div class="bridge-intro"><span class="ico">${I("flow")}</span><div class="grow"><b>외부 AI 작업기</b><p class="m wrap">비공개 대기열에 작업 배정 · 각 AI에서 직접 수락</p></div></div>
  <div class="bridge-agents">${Object.values(bridgeAgents).map(name=>`<span>${I("cpu")}${esc(name)}</span>`).join("")}</div>
  <button class="btn" id="bridgeOpen">작업기 연결 · 배정 ${I("chev")}</button></div>
  <div class="section-title"><h2>기존 인계 상태</h2><button data-reload="1">${I("refresh")} 새로고침</button></div>
  ${j ? `<div class="kpis handoff-kpis">
    <div class="card kpi"><div class="lbl">검수 완료</div><div class="num pos">${stats.done}</div></div>
    <div class="card kpi"><div class="lbl">실패·차단</div><div class="num ${stats.failed+stats.blocked ? "neg" : ""}">${stats.failed+stats.blocked}</div></div>
    <div class="card kpi"><div class="lbl">대기·검수 전</div><div class="num">${stats.todo+stats.unreviewed}</div></div>
    <div class="card kpi"><div class="lbl">인계 완료</div><div class="num">${stats.taken}</div></div>
  </div><div class="filter-bar"><label>작업 상태 <select id="handoffFilter"><option value="all">전체 (${jobs.length})</option>${Object.entries(label).map(([key,name])=>`<option value="${key}" ${handoffFilter===key?"selected":""}>${name} (${stats[key]})</option>`).join("")}</select></label><span class="filter-count">${visible.length}건 · 마지막 인계 ${esc(j.beat ? ago(j.beat) : "기록 없음")}</span></div>
  <div class="card task-list">${visible.length ? visible.map(([id,v])=>`<div class="row task-row"><span class="task-icon ${v.status === "failed" || v.status === "blocked" ? "issue" : ""}">${I(v.status === "done" ? "check" : v.status === "failed" || v.status === "blocked" ? "alert" : "doc")}</span><div class="grow"><div class="t wrap">${esc(id)}</div><div class="m wrap">${esc(v.ai || "담당 미정")} · ${v.tries || 0}회${v.reviewer ? " · 검수 "+esc(v.reviewer) : ""}</div></div><span class="pill ${v.status==="failed"||v.status==="blocked"?"bad":v.status==="done"?"ok":"candidate"}">${esc(label[v.status] || v.status)}</span></div>`).join("") : `<div class="empty"><b>${jobs.length ? "선택한 상태의 작업이 없어요" : "등록된 인계 작업이 없어요"}</b></div>`}</div>` : '<div class="card alert"><b>인계 상태를 확인하지 못했어요</b><p class="m wrap">작업이 없다는 의미가 아닙니다. 새로고침 후 다시 확인해 주세요.</p></div>'}
  <div class="section-title"><h2>영상 제작 이어서 진행</h2></div><div class="card"><p class="m wrap">승인된 원본 소스·대본과 음성이 준비된 작업은 기존 PC 렌더 환경에서 계속 제작할 수 있어요. 위 인계 목록은 렌더 진행률이나 실제 Claude 잔여량이 아닙니다.</p><div class="btns"><button class="btn" data-go="#pc">PC 영상공장</button><button class="btn ghost" data-go="#make">영상 제작</button></div><p class="note">AI 없이 준비된 몸 상식 과학 편을 처리하는 <a href="https://github.com/gogonaver12-bot/link/blob/jarvis-offline-body-20261226/factory/OFFLINE.md" target="_blank" rel="noopener">오프라인 제작 가이드</a> · <a href="https://github.com/gogonaver12-bot/link/blob/jarvis-offline-studio-20261226/tools/offline/OFFLINE.md" target="_blank" rel="noopener">입체 영상 재개 가이드</a>도 확인할 수 있어요.</p></div>
  <div class="btns"><button class="btn ghost" data-reload="1">상태 새로고침</button><a class="btn ghost" target="_blank" rel="noopener" href="https://github.com/${esc(REPO)}/actions/workflows/handoff.yml">인계 실행 로그</a></div>
  <p class="note">앱에서는 인계 작업 이름·상태만 조회해요. 암호화된 원문이나 키를 공개하지 않습니다.</p>`;
}
function viewMoreHub() {
  const tiles = GROUPS.find((g) => g.id === "more").pages.slice(1);
  const tile = (attr, icon, t, m) => `<a class="tile" ${attr}><span class="ico">${I(icon)}</span><b>${t}</b><span>${m}</span></a>`;
  return `<h1 class="page">더보기</h1><p class="sub">자주 안 쓰는 메뉴와 설정은 모두 여기 있어요</p>
  <div class="tiles">${tiles.map(([id, name, icon]) => tile(`href="#${id}"`, icon, name, MORE_DESC[id] || "")).join("")}</div>
  <div class="section-title"><h2>설정·연결</h2></div>
  <div class="tiles">
    ${tile('data-open="keys"', "key", "키 넣기", "AI·서비스 키를 폰에서 바로")}
    ${tile('data-open="google"', "link", "구글 연결", "유튜브·블로그 1회 연결")}
    ${tile('data-open="hubsearch"', "search", "스킬 찾기", "이미 있는 스킬·도구 검색")}
    ${tile('data-open="settings"', "gear", "설정", "토큰 · 밝기 · 새 버전")}
  </div>`;
}
const CMDNAME = [[/^feedback add/, "영상 피드백"], [/^local plan/, "PC 렌더 쇼츠 대본"], [/^search all/, "통합 검색"], [/^hub$/, "스킬 통합"], [/^story plan/, "Flow 장면용 대본"], [/^story render/, "스토리 완성"], [/^order /, "주문 납품본 만들기"], [/^story new/, "새 AI 스토리 + 1화"], [/^story next/, "AI 스토리 다음 화"], [/^shorts --skip/, "대본 빼기"], [/^shorts.*--private/, "영상 테스트 제작"], [/^shorts/, "영상 제작"],
  [/^benchmark/, "인기 영상 분석"], [/^test all/, "생존 토너먼트"], [/^test /, "생존 테스트·개선"], [/^blog/, "블로그 글"], [/^pipeline run/, "파이프라인 실행"], [/^pipeline new/, "파이프라인 만들기"], [/^daily$|^schedule$/, "일일 자동운영"], [/^biz scout/, "사업 발굴"], [/^biz review/, "ROI 리뷰"], [/^biz approve/, "사업 승인"],
  [/^biz log/, "매출 기록"], [/^agent upgrade/, "팀 업그레이드"], [/^agent new/, "새 팀 만들기"], [/^jobs$|^push$/, "작업큐 처리"],
  [/^ai arena/, "AI 대결"], [/^ai ask/, "AI 질문"], [/^news add/, "사이트 추가"], [/^news/, "정보 수집"], [/^export$/, "데이터 갱신"]];
const cmdName = (c) => { const hit = CMDNAME.find(([re]) => re.test(c || "")); return hit ? hit[1] + (/--market (\w+)/.exec(c) ? " " + /--market (\w+)/.exec(c)[1] : "") : "목표: " + (c || "").slice(0, 30); };
const cmdRow = (c, i) => `<div class="row tap" data-cmdlog="${i}"><span class="dot ${c.ok ? "" : "bad"}"></span>
  <div class="grow"><div class="t">${esc(cmdName(c.cmd))} ${c.ok ? "" : "· 실패"}</div><div class="m">${esc((c.output || "").split("\n").filter(Boolean).slice(-1)[0] || "")}</div></div>
  <span class="m">${ago(c.ts)}</span></div>`;
const reportRow = (r) => `<a class="row tap report-row" href="#report=${encodeURIComponent(r.file)}"><div class="score ic">${I("doc")}</div>
  <div class="grow"><div class="t">${esc(r.title)}</div><div class="m">${ago(r.date)} · ${esc(r.file.replace("reports/", ""))}</div></div></a>`;

/* ───────── 화면: 사업 ───────── */
function viewBiz() {
  if (D.empty) return `<div class="skeleton"></div>`;
  const list = D.ideas.filter((i) => bizFilter === "all" || i.status === bizFilter).sort((a, b) => b.score - a.score);
  const cnt = (s) => D.ideas.filter((i) => s === "all" || i.status === s).length;
  return `<h1 class="page">사업 아이디어</h1><p class="sub">발굴 → 생존 테스트 → 실행 → ROI 판정 · 살아남은 것만 진행</p>
  <button class="btn ghost" style="margin-bottom:12px" data-cmd="test all" data-label="전체 생존 테스트">전체 생존 테스트 (사업·파이프라인)</button>
  <div class="seg">${["all", "active", "candidate", "killed"].map((s) =>
    `<button data-filter="${s}" class="${bizFilter === s ? "on" : ""}">${s === "all" ? "전체" : STATUS[s]} ${cnt(s)}</button>`).join("")}</div>
  ${list.length ? list.map((i) => {
    const m = i.metrics, lr = i.last_review;
    return `<div class="card tap" data-idea="${esc(i.id)}"><div class="row">
      <div class="score">${Math.round(i.score)}</div>
      <div class="grow"><div class="t">${esc(i.title)}</div><div class="m">${esc(i.market)} · ${esc(i.platform)} · ${esc(i.model)}</div></div>
      <span class="pill ${esc(i.status)}">${STATUS[i.status] || esc(i.status)}</span></div>
      ${i.viability ? `<div class="m" style="margin-top:6px">흑자 확률 ${Math.round(i.viability.sim.p_profit * 100)}% · 90일 ${usd(i.viability.sim.rev_p50)}${i.killed_by ? " · " + esc(i.killed_by) + " 탈락" : ""}</div>` : ""}
      ${m ? `<div class="chips"><span class="pill">매출 ${usd(m.revenue)}</span><span class="pill ${m.roi >= 0 ? "ok" : "bad"}">ROI ${(m.roi * 100).toFixed(0)}%</span>
        <span class="pill">${m.age}일차</span>${lr ? `<span class="pill ${esc(lr.action)}">${ACTION[lr.action] || ""}</span>` : ""}</div>` : ""}</div>`;
  }).join("") : empty("", "아직 사업 아이디어가 없어요", "AI가 국가별로 돈 되는 사업을 찾아 점수를 매겨요", { attr: 'data-open="scout"', label: "사업 발굴 시작" })}`;
}
const fileUrl = (f) => `../${f.split("/").map(encodeURIComponent).join("/")}`;
function viaBox(i) {
  const v = i.viability;
  if (!v) return i.status === "killed" ? "" : `<div class="field"><label>생존 테스트</label><div class="card"><div class="m wrap">인터넷 조사 → AI 3개 경쟁 추정 → 2,000번 수익 시뮬레이션으로 살아남을지 판정해요</div>
    <button class="btn" style="margin-top:12px" data-cmd="test ${esc(i.id)}" data-label="생존 테스트">테스트하기</button></div></div>`;
  const s = v.sim;
  return `<div class="field"><label>생존 테스트 · ${esc(v.date)}</label><div class="card">
    <div class="row"><span class="pill ${v.pass ? "ok" : v.hold ? "candidate" : "bad"}">${v.pass ? "생존" : v.hold ? "보류" : "탈락"}</span><div class="grow m wrap">${esc(v.why)}</div></div>
    <div class="kv"><div><b>${Math.round(s.p_profit * 100)}%</b><span>흑자 확률</span></div><div><b>${(s.roi_p50 * 100).toFixed(0)}%</b><span>ROI 중앙</span></div>
      <div><b>${usd(s.rev_p50)}</b><span>90일 매출</span></div><div><b>${s.breakeven_p50 > s.days ? "–" : s.breakeven_p50 + "일"}</b><span>손익분기</span></div></div>
    <div class="note">90일 매출 범위(비관~낙관): ${usd(s.rev_p10)} ~ ${usd(s.rev_p90)} · ${s.runs.toLocaleString()}번 시뮬레이션</div>
    ${(v.estimates || []).length ? `<div class="note"><b>AI 경쟁 추정</b>${v.estimates.map((e) => `<div>· ${esc(e.role)} <span class="m">${esc(e.model)}</span> — 가격 ${usd(e.price_usd)}, 전환 ${esc(e.conv_rate_pct)}%, 하루 ${esc(e.visitors_low)}~${esc(e.visitors_high)}명</div>`).join("")}</div>` : ""}
    ${(v.risks || []).length ? `<div class="note"><b>위험</b> ${v.risks.map(esc).join(" · ")}</div>` : ""}
    ${(v.evidence || []).length ? `<div class="note md"><b>근거</b>${md(v.evidence.map((x) => "- " + x).join("\n"))}</div>` : ""}
    <button class="btn ghost small" style="margin-top:10px" data-cmd="test ${esc(i.id)}" data-label="생존 테스트">${i.status === "killed" ? "개선해서 살리기" : "다시 테스트"}</button></div></div>`;
}
function upBox(ups, ver) {  // 탈락 → 진단 → 개선안 → 재테스트 기록
  if (!(ups || []).length) return "";
  return `<div class="field"><label>자동 개선 기록${ver > 1 ? " · 지금 v" + ver : ""}</label><div class="card">${ups.map((u) => u.error
    ? `<div class="m">개선안 만들기 실패: ${esc(u.error)}</div>`
    : `<div class="row" style="align-items:flex-start"><span class="pill ${u.pass ? "ok" : u.adopted ? "candidate" : "bad"}">${u.round}차 ${u.pass ? "생존" : u.adopted ? "채택" : "버림"}</span>
      <div class="grow"><div class="t wrap">${esc(u.title)}</div><div class="m wrap">${esc((u.diagnosis || []).join(" · "))}</div>
      <div class="m wrap">${esc((u.changes || []).join(" · "))}</div><div class="m wrap">${esc(u.result)}</div></div></div>`).join("")}</div></div>`;
}
function productBox(i) {
  const pr = i.product;
  if (i.status === "killed") return "";
  if (!pr) return `<div class="field"><label>판매할 상품</label><div class="card"><div class="m wrap">AI가 목차·장별 원고·PDF·판매 페이지 문구까지 한 번에 만들어요 (무료 AI 사용, 약 3~5분)</div>
    <button class="btn" style="margin-top:12px" data-cmd="make ${esc(i.id)}" data-label="상품 만들기">상품 만들기</button></div></div>`;
  const listing = `${pr.dir}/판매페이지.md`;
  return `<div class="field"><label>만든 상품 · ${esc(pr.made)}</label><div class="card"><div class="t wrap">${esc(pr.title)}</div>
    <div class="m">${pr.files.length}개 파일</div><div class="btns">
    ${pr.pdf ? `<a class="btn" style="text-align:center" href="${fileUrl(pr.pdf)}" target="_blank" rel="noopener">PDF 보기</a>` : ""}
    <button class="btn ghost" data-go="#report=${encodeURIComponent(listing)}">판매 페이지</button></div>
    <button class="btn ghost" style="margin-top:8px" data-cmd="make ${esc(i.id)}" data-label="상품 다시 만들기">다시 만들기</button></div></div>`;
}
function ideaSheet(id) {
  const i = D.ideas.find((x) => x.id === id); if (!i) return "";
  const m = i.metrics, lr = i.last_review;
  return `<h3>${esc(i.title)}</h3><div class="chips"><span class="pill ${esc(i.status)}">${STATUS[i.status] || ""}</span>
    <span class="pill accent">${esc(i.market)}</span><span class="pill">${esc(i.platform)}</span><span class="pill">${Math.round(i.score)}점</span></div>
  ${m ? `<div class="kv"><div><b>${usd(m.revenue)}</b><span>매출</span></div><div><b>${usd(m.cost)}</b><span>비용</span></div>
    <div><b class="${m.roi >= 0 ? "pos" : "neg"}">${(m.roi * 100).toFixed(0)}%</b><span>ROI</span></div><div><b>${m.age}</b><span>일차</span></div></div>` : ""}
  ${lr && lr.plan ? `<div class="field"><label>최근 판정: ${ACTION[lr.action] || ""}</label><div class="card md">${md(lr.plan)}</div></div>` : ""}
  <div class="field"><label>오늘 바로 할 첫 행동</label><div class="card">${esc(i.first_step)}</div></div>
  <div class="field"><label>점수 상세</label>${Object.entries(i.scores || {}).map(([k, v]) =>
    `<div class="crit"><span>${CRIT[k] || esc(k)}</span><div class="bar"><i style="width:${Math.max(0, Math.min(100, v))}%"></i></div><b>${v}</b></div>`).join("")}</div>
  <div class="field"><label>근거</label><div class="card md">${md(i.evidence || "")}</div></div>
  ${viaBox(i)}
  ${upBox(i.upgrades, i.version)}
  ${productBox(i)}
  <div class="btns">${i.status === "candidate" ? `<button class="btn" data-cmd="biz approve ${esc(i.id)}" data-label="사업 승인">승인하고 시작</button>`
    : `<button class="btn ghost" data-cmd="biz review" data-label="ROI 리뷰">다시 판정</button>`}
    <button class="btn ghost" data-open="log" data-id="${esc(i.id)}">매출 기록</button></div>`;
}

/* ───────── 화면: 팀 ───────── */
function viewTeam() {
  if (D.empty) return `<div class="skeleton"></div>`;
  return `${backMore}<h1 class="page">AI 팀</h1><p class="sub">점수가 낮은 팀은 프롬프트가 자동으로 업그레이드돼요</p>
  ${D.team.map((t) => `<div class="card"><div class="row">
    <div class="avatar" style="--h:${hue(t.name)}">${esc(t.title[0])}</div>
    <div class="grow"><div class="t">${esc(t.title)}</div><div class="m">${esc(t.name)} · v${t.version} · ${t.model === "auto" ? "무료 AI 우선" : esc(t.model)}</div></div>
    <div class="score">${t.avg ?? "–"}</div></div>
    <div class="bar ${t.avg != null && t.avg < 6.5 ? "bad" : ""}"><i style="width:${(t.avg || 0) * 10}%"></i></div>
    <div class="chips">${t.tools.map((x) => `<span class="pill">${esc(x)}</span>`).join("")}${t.skills.map((x) => `<span class="pill accent">${esc(x)}</span>`).join("")}</div>
    ${t.last_feedback ? `<div class="note">${esc(t.last_feedback)}</div>` : ""}</div>`).join("")}
  <div class="btns"><button class="btn ghost" data-cmd="agent upgrade" data-label="팀 업그레이드">팀 업그레이드</button>
    <button class="btn" data-open="newagent">＋ 새 팀 만들기</button></div>`;
}

/* ───────── 화면: 영상 제작 ───────── */
function viewMake() {
  if (D.empty) return `<div class="skeleton"></div>`;
  const S = D.studio || {}, av = S.ai_video || {}, L = S.last;
  const chip = (ok, on, off, open) => `<span class="pill ${ok ? "ok" : "candidate"} ${!ok && open ? "tap" : ""}" ${!ok && open ? `data-open="${open}"` : ""}>${ok ? "✓ " + on : "✗ " + off}</span>`;
  const li = L ? (D.commands || []).findIndex((c) => c.ts === L.ts) : -1;
  return `<div id="runbox">${runCard()}</div><h1 class="page">영상 만들기</h1><p class="sub">${esc(S.channel || "")} · 설정된 목표: 하루 ${S.per_day || 1}개 · 실제 결과는 아래 기록에서 확인</p>
  <div class="section-title"><h2>1. 정보 쇼츠 만들기</h2></div>
  <div class="card"><div class="field" style="margin-top:0"><label>주제 (비우면 AI가 인기 영상 분석해서 골라요)</label>
    <input id="vTopic" maxlength="120" placeholder="예: AI한테 내 하루 일정 짜달라 했더니"></div>
    <div class="btns"><button class="btn ghost" id="vTest">비공개로 시험</button><button class="btn" id="vMake">만들기</button></div>
    <div class="m" style="margin-top:8px">대본 → 훅 채점 → 표지 문구 → 영상·자막 → 업로드 시도 · 실행 결과는 단계별로 확인하세요.</div></div>
  <div class="section-title"><h2>2. 다큐 영상 만들기</h2></div>
  <div class="card"><div class="t">시네마틱 다큐 (얼굴 없는 채널)</div>
    <div class="m">주제 한 줄 → AI 대본·한국어 음성 → 카메라가 카드 보드를 훑는 영상 + 효과음·자막 · 사진·유료 API 없음 · 약 5~10분 · 끝나면 ‘영상 보기’에 떠요(업로드는 안 함)</div>
    <input id="fmTopic" maxlength="120" style="margin-top:8px;width:100%" placeholder="예: 커피 한 잔이 만들어지기까지">
    <div class="chips" id="fmAsp" style="margin-top:8px"><button class="pill accent" data-lk="16:9">가로 16:9</button><button class="pill" data-lk="9:16">세로 9:16</button></div>
    <div class="chips" id="fmLook" style="margin-top:6px"><button class="pill accent" data-lk="studio">스튜디오</button><button class="pill" data-lk="night">밤</button><button class="pill" data-lk="blueprint">설계도</button><button class="pill" data-lk="paper">종이</button><button class="pill" data-lk="charcoal">차콜</button></div>
    <div class="btns" style="margin-top:8px"><button class="btn ghost" id="fmPc">내 PC로 만들기</button><button class="btn" id="fmBtn">다큐 만들기</button></div>
    <div class="m" style="margin-top:6px">PC 영상공장 = 대본은 여기서, 렌더·목소리(Supertonic)는 PC에서 → '방금 만든 영상'</div></div>
  <div class="section-title"><h2>3. 공포·뉴스 쇼츠 만들기 (PC)</h2></div>
  <div class="card"><div class="t">PC 렌더 쇼츠 (호러 3D · AI 뉴스)</div>
    <div class="m">대본은 여기서 만들고, 렌더는 PC(영상 공장)에서 — PC에서 run_local_jobs.bat 실행하면 '방금 만든 영상'으로 와요</div>
    <div class="chips" id="lcKind"><button class="pill accent" data-lk="horror">호러 3D</button><button class="pill" data-lk="ainews">AI 뉴스</button></div>
    <input id="lcBrief" maxlength="160" style="margin-top:8px;width:100%" placeholder="브리프 (예: 아파트 복도 불이 하나씩 켜지는 이야기)">
    <button class="btn" id="lcBtn" style="margin-top:8px;width:100%">공포·뉴스 쇼츠 만들기</button>
    ${(D.local_jobs || []).length ? D.local_jobs.slice(0, 4).map((j) => `<div class="row" style="padding:6px 0"><span class="pill ${j.status === "done" ? "ok" : j.status === "failed" ? "bad" : "candidate"}">${{ done: "완료", failed: "실패", pending: "PC 대기" }[j.status] || j.status}</span>
      <div class="grow"><div class="t">${esc(j.title)}</div><div class="m">${esc(j.kind)}${j.mb ? " · " + j.mb + "MB" : ""}</div></div></div>`).join("") : ""}</div>
  <div class="quick" style="margin-top:10px">
    <button class="qbtn" data-cmd="benchmark" data-label="인기 영상 분석"><span class="ico">${I("trend")}</span>인기 영상 분석</button>
    <button class="qbtn" data-go="#videos"><span class="ico">${I("play")}</span>영상 보기</button>
    <button class="qbtn" data-open="music"><span class="ico">${I("music")}</span>음악 등록</button></div>
  ${L ? `<div class="section-title"><h2>최근 제작 결과</h2></div><div class="card">${li >= 0 ? cmdRow(L, li)
    : `<div class="row"><span class="dot ${L.ok ? "" : "bad"}"></span><div class="grow"><div class="t">${esc(cmdName(L.cmd))}</div><div class="m">${ago(L.ts)}</div></div></div>`}</div>` : ""}
  <div class="section-title"><h2>대기 중인 대본 ${S.queue_total || 0}개</h2></div>
  ${(S.queue || []).length ? `<div class="card">${S.queue.map((x) => `<div class="row"><div class="score" style="color:${x.score < 50 ? "var(--warn)" : "var(--ok)"}">${x.score}</div>
      <div class="grow"><div class="t">${esc(x.title)}</div><div class="m clamp2">${esc(x.hook)} · ${x.lines}문장</div></div>
      <button class="btn small ghost" data-cmd="shorts --skip ${esc(x.id)}" data-label="대본 빼기">빼기</button></div>`).join("")}
    <div class="note">숫자 = 훅 점수 · 50점 미만은 AI가 고쳐 쓰고 만들어요 · 최신 대본부터 제작</div></div>`
    : empty("", "대기 중인 대본이 없어요", "만들기를 누르면 AI가 대본부터 써요")}
  <details class="more-box"><summary>준비 상태 <span>채널 · 음악 · AI 영상 연결</span></summary>
  <div class="card"><div class="t">준비 상태</div><div class="chips">
    ${chip(S.new_channel, "새 채널 연결됨", "새 채널 미연결 → 비공개로 올림", "newchan")}
    ${chip(S.music, "배경음악", "배경음악 없음(효과음만)", "music")}
    ${chip(av.on, `AI 영상 ${usd(av.spent)}/${usd(av.budget)}`, "AI 영상 꺼짐")}
    ${chip(S.ai_images, "AI 이미지", "AI 이미지 꺼짐")}</div>
    ${S.concept ? `<div class="note">${esc(S.concept)}</div>` : ""}</div>
  </details>`;
}

const GENRES = ["판타지", "SCP 인터뷰", "로맨스", "호러", "SF", "학원물", "어린이 동화"];

/* ───────── 화면: AI 실사 스토리 ───────── */
function viewStory() {
  if (D.empty) return `<div class="skeleton"></div>`;
  const SS = D.stories || [], S = D.studio || {};
  const imgUrl = (p) => `../${p.split("/").map(encodeURIComponent).join("/")}`;
  return `<div id="runbox">${runCard()}</div><h1 class="page">드라마 만들기</h1>
  <p class="sub">인물 사진을 먼저 만들고 장면마다 같은 얼굴로 그려요 · 대본 Fable(없으면 무료 AI) · 그림 Gemini · 인물별 목소리</p>
  ${(() => { const ch = (D.channels || []).find((c) => c.id === "youtube_story");
    return ch ? `<div class="chips"><span class="pill ${ch.ready ? "ok" : "candidate"} ${ch.ready ? "" : "tap"}" ${ch.ready ? "" : 'data-open="storychan"'}>${ch.ready ? "✓ " + esc(ch.name) + " 연결됨" : "✗ 스토리 채널 미연결 → 비공개로 올림 (눌러서 방법 보기)"}</span></div>` : ""; })()}
  ${S.ai_images ? "" : `<div class="note">AI 이미지가 꺼져 있어요</div>`}
  <div class="card"><div class="field" style="margin-top:0"><label>새 시리즈 — 한 줄 줄거리</label>
    <input id="stLog" maxlength="160" placeholder="예: 시골 소녀가 아무도 못 뽑던 바위 속 검을 뽑아버린다"></div>
    <div class="chips" id="stGenre">${GENRES.map((g, k) => `<button class="pill ${k ? "" : "accent"}" data-genre="${esc(g)}">${esc(g)}</button>`).join("")}</div>
    <button class="btn" id="stNew" style="margin-top:12px;width:100%">시리즈 만들고 1화 제작</button>
    <div class="m" style="margin-top:8px">인물 설정 → 인물 사진 → 1화 대본 → 장면 이미지 → 목소리·자막·음악 → 업로드 · 약 6~10분<br>
    오리지널 캐릭터만 써요(기존 작품 캐릭터는 저작권 문제로 제외)</div></div>
  <div class="section-title"><h2>내 시리즈 ${SS.length}개</h2></div>
  ${SS.length ? SS.map((b) => `<div class="card">
    <div class="row" style="padding:0"><div class="grow"><div class="t">${esc(b.title)}</div><div class="m">${esc(b.genre)} · ${b.episodes.length}화 제작 / 계획 ${b.planned}화</div></div>
      <button class="btn small" data-cmd="story next ${esc(b.slug)}" data-label="${esc(b.title)} 다음 화">▶ ${b.episodes.length + 1}화 자동</button></div>
    <div class="m wrap" style="margin-top:6px">${esc(b.logline)}</div>
    ${castBox(b)}
    ${checkBox(b)}
    ${geminiBox(b)}
    ${b.episodes.length ? `<div class="eps">${b.episodes.map((e) => `<a class="ep" ${e.video ? `href="https://youtube.com/shorts/${encodeURIComponent(e.video)}" target="_blank" rel="noopener"` : ""}>
      <b>${e.n}화</b><span>${esc(e.title)}</span><small>${e.video ? "▶ 보기" : e.uploaded ? "" : "업로드 전"}</small></a>`).join("")}</div>` : ""}</div>`).join("")
    : empty("", "아직 시리즈가 없어요", "한 줄 줄거리를 넣고 만들기를 누르면 1화까지 자동으로 만들어요")}`;
}

function geminiBox(b) {  // 폰 Gemini 앱(플러스)으로 장면 영상을 만들어 올리면, 목소리·자막·음악·업로드는 자동
  const imgUrl = (p) => `../${p.split("/").map(encodeURIComponent).join("/")}`;
  if (!b.plan) return `<div class="gem"><div class="t">Google Flow로 말하는 장면 만들기 (플러스 구독)</div>
    <div class="m">다음 화 대본과 장면별 프롬프트(대사 포함)를 먼저 만들어요 → Flow에서 인물 사진을 재료로 넣고 생성 → 여기 올리기 → 목소리·음악·업로드 자동</div>
    <button class="btn small ghost" style="margin-top:8px" data-cmd="story plan ${esc(b.slug)}" data-label="Flow 장면용 대본">${b.episodes.length + 1}화 Flow 장면 프롬프트 만들기</button></div>`;
  const P = b.plan, up = P.scenes.filter((s) => s.clip).length;
  return `<div class="gem"><div class="t">${P.n}화 '${esc(P.title)}' — Flow 장면 ${up}/${P.scenes.length}개 올림</div>
    <ol class="steps-ol" style="font-size:12px;margin:6px 0"><li>인물 사진을 길게 눌러 저장</li>
      <li><a href="${esc(store.get("flow_url") || "https://labs.google/fx/tools/flow")}" target="_blank" rel="noopener">${store.get("flow_url") ? "내 Flow 프로젝트" : "Google Flow"}</a> → <b>재료로 동영상(Ingredients)</b> → 사진 첨부 + 프롬프트 붙여넣기 → 세로 9:16 → 생성 → 다운로드 (Gemini 앱 동영상도 가능)</li>
      <li>영상 올리기 — 대사 장면은 영상 속 목소리를 그대로 써요 · 못 만든 장면은 자동으로 채워요</li></ol>
    ${P.scenes.some((s) => s.flow) ? `<div class="m" style="margin:4px 0">표시 장면 ${P.scenes.filter((s) => s.flow).length}개(대사·첫 장면·마지막)부터 Flow로 만드세요 — 크레딧이 모자라면 나머지는 자동으로 채워요</div>` : ""}
    ${P.scenes.map((s) => `<div class="gem-sc ${s.clip ? "done" : ""}"><b class="${s.flow ? "star" : ""}">${s.i + 1}</b><div class="grow"><div class="t wrap">${esc(s.line)}</div>
      ${s.ingredients ? `<div class="m wrap" style="font-size:11px">${esc(s.ingredients)}</div>` : ""}
      <div class="gem-refs">${(s.refs || []).map((r) => `<img src="${imgUrl(r)}" alt="인물 사진 — 길게 눌러 저장">`).join("")}</div>
      <div class="btns" style="grid-template-columns:1fr 1fr;margin-top:6px"><button class="btn small ghost" data-copy="${esc(s.prompt)}">프롬프트</button>
      <label class="btn small ${s.clip ? "ghost" : ""}" style="text-align:center">${s.clip ? "✓ 다시 올리기" : "영상 올리기"}<input type="file" accept="video/*" hidden
        data-upslug="${esc(b.slug)}" data-upn="${P.n}" data-upi="${s.i}"></label></div></div></div>`).join("")}
    <div class="btns" style="margin-top:10px"><a class="btn ghost" style="text-align:center" href="${esc(store.get("flow_url") || "https://labs.google/fx/tools/flow")}" target="_blank" rel="noopener">${store.get("flow_url") ? "내 Flow 프로젝트 열기" : "Flow 열기"}</a>
      <button class="btn ghost" data-copy="${esc(P.scenes.map((s) => `[장면 ${s.i + 1}] ${s.ingredients ? s.ingredients + "\n" : ""}${s.prompt}`).join("\n\n"))}">프롬프트 전부 복사</button></div>
    <button class="btn" style="margin-top:10px;width:100%" data-cmd="story render ${esc(b.slug)}" data-label="${esc(b.title)} ${P.n}화 완성">${P.n}화 자동 완성하기</button>
    <p class="note" style="margin-top:6px">누르면 끝까지 자동: 올린 영상 → (결제 연결 시) 장면부터 같은 구글 영상 AI로 자동 생성(월 예산 안) → 나머지 무료 영상·그림 → 목소리·소리·업로드</p></div>`;
}
async function uploadClip(input) {
  const f = input.files[0]; if (!f) return;
  if (!token()) return openSheet(noTokenSheet(""));
  if (f.size > 45e6) return toast("45MB 이하 영상만 올릴 수 있어요");
  const path = `stories/${input.dataset.upslug}/clips/ep${String(input.dataset.upn).padStart(2, "0")}-${String(input.dataset.upi).padStart(2, "0")}.mp4`;
  toast(`올리는 중… (${(f.size / 1e6).toFixed(1)}MB)`);
  const b64 = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",")[1]); r.onerror = no; r.readAsDataURL(f); });
  let sha;
  try { sha = (await gh(`/repos/${REPO}/contents/${path}?ref=main`)).sha; } catch { /* 처음 올림 */ }
  try {
    await gh(`/repos/${REPO}/contents/${path}`, { method: "PUT", body: JSON.stringify({ message: `story clip ${path}`, content: b64, branch: "main", ...(sha ? { sha } : {}) }) });
    toast("장면 영상 올림 — 1~2분 뒤 새로고침하면 ✓ 표시");
  } catch (e) {
    const c = String(e.message).slice(0, 3);
    openSheet(c === "403" || c === "404" ? `<h3>올리기 권한이 필요해요</h3><ol class="steps-ol"><li><a target="_blank" rel="noopener" href="https://github.com/settings/personal-access-tokens">GitHub 토큰 설정</a> → 쓰고 있는 토큰 → Edit</li>
      <li>Repository permissions → <b>Contents: Read and write</b> 추가</li><li>Update → 다시 올리기</li></ol>` : `<h3>올리기 실패</h3><p class="sub">${esc(e.message)}</p>`);
  }
}
document.addEventListener("change", (e) => { if (e.target.dataset && e.target.dataset.upslug) uploadClip(e.target); });

/* ───────── 캐릭터 카드: Flow 캐릭터 이미지 올리기 + 고정 외모 + 일관성 점검 ───────── */
const CHAR_KINDS = [["", "본 사진"], ["talk", "대사 얼굴"], ["smile", "표정"], ["side", "옆모습"]];
function castBox(b) {
  const imgUrl = (p) => `../${p.split("/").map(encodeURIComponent).join("/")}`;
  return `<div class="cast">${b.characters.map((c) => `<div>${c.img ? `<img src="${imgUrl(c.img)}" alt="" loading="lazy">` : `<span class="noimg"></span>`}<b>${esc(c.name)}${c.flow ? ' <span class="pill ok" style="font-size:10px;padding:1px 5px">flow</span>' : ""}</b><small>${esc(c.role)}</small></div>`).join("")}</div>
    <details class="gem" style="margin-top:8px"><summary class="t">캐릭터 카드 · Flow 이미지 올리기</summary>
    <div class="m">Flow에서 받은 캐릭터 이미지를 올리면 자동 사진보다 먼저 쓰고, 모든 회차·장면에 같은 얼굴·옷으로 넣어요</div>
    ${b.characters.map((c) => `<div class="gem-sc"><div class="grow"><div class="t">${esc(c.name)} <small>(${esc(c.id || "")})</small> ${c.flow ? "✓ Flow 원본" : "자동 생성 사진"}</div>
      <div class="gem-refs">${(c.extra || []).map((x) => `<img src="${imgUrl(x.img)}" alt="${esc(x.kind)}" title="${esc(x.kind)}${x.flow ? " · flow" : ""}">`).join("")}</div>
      <div class="m wrap" style="font-size:11px">${esc(c.lock || "")}</div>
      <div class="btns" style="grid-template-columns:repeat(4,1fr);margin-top:6px">${CHAR_KINDS.map(([k, lab]) => `<label class="btn small ghost" style="text-align:center;font-size:11px">${lab}<input type="file" accept="image/*" hidden
        data-charslug="${esc(b.slug)}" data-charid="${esc(c.id || "")}" data-charkind="${k}"></label>`).join("")}</div></div></div>`).join("")}</details>`;
}
function checkBox(b) {
  const C = b.check, T = b.threads || [];
  if (!C && !T.length) return "";
  return `<div class="gem" style="margin-top:8px"><div class="t">일관성 점검 ${C ? `(${C.n}화 · ${esc(C.by)})` : ""}</div>
    ${C ? `<div class="m">${C.ok ? "설정집·장부와 맞아요" : `${C.issues.length}건 발견${C.rewrote ? " → AI가 고쳐 다시 씀" : ""}`} · 검사: ${esc((C.items || []).join("·"))}</div>
    ${(C.issues || []).map((x) => `<div class="m wrap" style="font-size:12px">• [${esc(x.type || "")}${x.scene ? " " + x.scene + "장면" : ""}] ${esc(x.detail || "")}</div>`).join("")}` : ""}
    ${T.length ? `<div class="m wrap" style="margin-top:4px">남은 떡밥: ${T.map(esc).join(" · ")}</div>` : ""}</div>`;
}
function toJpeg(f, max = 1280) {  // 폰 사진(png·webp·heic 미리보기 등) → jpg로 줄여서
  return new Promise((ok, no) => { const u = URL.createObjectURL(f), im = new Image();
    im.onload = () => { const k = Math.min(1, max / Math.max(im.width, im.height)), cv = document.createElement("canvas");
      cv.width = Math.round(im.width * k); cv.height = Math.round(im.height * k); cv.getContext("2d").drawImage(im, 0, 0, cv.width, cv.height);
      URL.revokeObjectURL(u); ok(cv.toDataURL("image/jpeg", 0.9).split(",")[1]); };
    im.onerror = () => { URL.revokeObjectURL(u); no(new Error("이미지를 읽지 못했어요")); }; im.src = u; });
}
async function putRepo(path, b64, message) {
  let sha;
  try { sha = (await gh(`/repos/${REPO}/contents/${path}?ref=main`)).sha; } catch { /* 처음 올림 */ }
  return gh(`/repos/${REPO}/contents/${path}`, { method: "PUT", body: JSON.stringify({ message, content: b64, branch: "main", ...(sha ? { sha } : {}) }) });
}
async function uploadChar(input) {
  const f = input.files[0]; if (!f) return;
  if (!token()) return openSheet(noTokenSheet(""));
  const d = input.dataset, base = `stories/${d.charslug}/chars/${d.charid}${d.charkind ? "-" + d.charkind : ""}`;
  toast("캐릭터 이미지 올리는 중…");
  try {
    await putRepo(`${base}.jpg`, await toJpeg(f), `story char ${base}.jpg (flow)`);
    await putRepo(`${base}.flow`, btoa(new Date().toISOString() + " flow\n"), `story char flow mark ${base}`);
    toast("Flow 캐릭터 이미지 올림 — 다음 장면부터 이 얼굴을 써요");
  } catch (e) {
    openSheet(`<h3>올리기 실패</h3><p class="sub">${esc(e.message)}</p><p class="sub">토큰에 Contents: Read and write 권한이 필요해요</p>`);
  }
}
document.addEventListener("change", (e) => { if (e.target.dataset && e.target.dataset.charslug) uploadChar(e.target); });

/* ───────── 화면: 채널 관리 — 채널마다 오늘 올릴 한 편, 성적, 다음에 고칠 점 (재료: data/channel_plan.json) ───────── */
let CPLAN = null, VNOTES = {}, VCOMMENTS = [], hubMore = new Set();
const noteOf = (id) => (VNOTES[id] || {}).note || "";
const liveAt = (it) => Date.parse(it.publish_at || it.uploaded_at || "") || 0;
const isLong = (it) => it.kind === "long";
function tzOffset(ms, tz) {  // 그 시각에 tz가 UTC보다 얼마나 앞서는지(ms)
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric", second: "numeric" })
    .formatToParts(new Date(ms)).map((x) => [x.type, Number(x.value)]));
  return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - Math.floor(ms / 1000) * 1000;
}
function slotTime(day, hm, tz) {  // day: {y,m,d} 그 나라 날짜, hm: "19:30" → UTC ms
  const [h, mi] = hm.split(":").map(Number), wall = Date.UTC(day.y, day.m - 1, day.d, h, mi);
  const first = wall - tzOffset(wall, tz); return wall - tzOffset(first, tz);
}
function nextSlot(key, now = Date.now()) {  // 그 채널에서 비어 있는 가장 가까운 추천 시각
  const p = (UPCH.find((c) => c.key === key) || {}).publish; if (!p || !(p.slots || []).length) return 0;
  const taken = new Set((UPQ.items || []).filter((i) => chOf(i) === key && i.publish_at).map((i) => Date.parse(i.publish_at)));
  UP_PENDING.forEach((v) => { if (v.channel === key && v.publish) taken.add(v.publish); });
  const base = now + tzOffset(now, p.tz);
  for (let n = 0; n < 13; n++) { const d = new Date(base + n * 864e5), day = { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate() };
    for (const hm of p.slots) { const t = slotTime(day, hm, p.tz); if (t > now + 25 * 60000 && !taken.has(t)) return t; } }
  return 0;
}
function whenText(ms, now = Date.now()) {
  const d = new Date(ms), day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const gap = Math.round((day(d) - day(new Date(now))) / 864e5), h = d.getHours();
  const part = h < 5 ? "새벽" : h < 12 ? "오전" : h < 18 ? "오후" : "저녁";
  return `${gap === 0 ? "오늘" : gap === 1 ? "내일" : `${d.getMonth() + 1}월 ${d.getDate()}일`} ${part} ${h % 12 || 12}시${d.getMinutes() ? ` ${d.getMinutes()}분` : ""}`;
}
const hubChannels = () => UPCH.filter((c) => !c.pending || (UPQ.items || []).some((i) => i.status === "uploaded" && chOf(i) === c.key));
const doneToday = (key, now = Date.now()) => { const day = (ms) => new Date(ms).toDateString();
  return (UPQ.items || []).filter((i) => i.status === "uploaded" && chOf(i) === key && (i.publish_at ? Date.parse(i.publish_at) > now || day(liveAt(i)) === day(now) : day(liveAt(i)) === day(now))); };
function pickFor(key) {  // 추천 순서대로, 이미 올렸거나 고쳐 달라고 한 영상은 건너뜀
  const open = (it) => it && ["ready", "failed"].includes(it.status) && !noteOf(it.id) && chOf(it) === key;
  for (const p of ((CPLAN?.channels || {})[key] || {}).picks || []) { const it = upItem(p.id); if (open(it)) return { it, reason: p.reason }; }
  const it = (UPQ.items || []).find((i) => open(i) && i.status === "ready"); return it ? { it, reason: "" } : null;
}
const hubTodo = () => hubChannels().filter((c) => !doneToday(c.key).length && pickFor(c.key)).length;
const madeBy = (it) => it.made_by ? `<div class="m">${esc(it.made_by)}가 만든 편이에요. Claude는 아직 안 봤어요.</div>` : "";
function hubPick(c) {
  const done = doneToday(c.key), sending = (UPQ.items || []).find((i) => i.status === "uploading" && chOf(i) === c.key);
  if (sending) return `<div class="card hub-done"><span class="dot warn"></span><div class="grow"><b>${esc(chName(c.key))}</b><div class="m">올리는 중이에요. 1~3분 뒤 새로고침해 주세요.</div></div></div>`;
  if (done.length && !hubMore.has(c.key)) { const last = done.sort((a, b) => liveAt(b) - liveAt(a))[0];
    return `<div class="card hub-done"><span class="dot"></span><div class="grow"><b>${esc(chName(c.key))}</b><div class="m clamp2">${last.publish_at && Date.parse(last.publish_at) > Date.now() ? `${whenText(Date.parse(last.publish_at))} 공개 예약됨` : "오늘 올렸어요"} · ${esc(last.title_edit || last.title)}</div></div>
      ${pickFor(c.key) ? `<button class="btn small ghost" data-hubmore="${esc(c.key)}">한 편 더</button>` : ""}</div>`; }
  const p = pickFor(c.key); if (!p) return `<div class="card hub-done"><span class="dot warn"></span><div class="grow"><b>${esc(chName(c.key))}</b><div class="m">올릴 영상이 없어요. 새 영상을 만들 차례예요.</div></div></div>`;
  const it = p.it, slot = nextSlot(c.key);
  return `<div class="card hub-pick"><button class="hub-thumb" data-upq="${esc(it.id)}" aria-label="영상 보기">${it.thumb_url ? `<img src="${esc(it.thumb_url)}" alt="" loading="lazy">` : `<video src="${esc(it.video_url)}#t=1" preload="metadata" muted playsinline></video>`}<span>${I("play")}</span></button>
    <div class="grow"><div class="m">${esc(chName(c.key))}</div><div class="t">${esc(it.title_edit || it.title)}</div>
      ${it.status === "failed" ? `<div class="m hub-bad">지난번에 못 올라갔어요: ${esc(upIssue(it)[0])}. ${esc(upIssue(it)[1])}</div>` : p.reason ? `<div class="m">${esc(p.reason)}</div>` : ""}${madeBy(it)}${slot ? `<div class="m">추천 시간: ${whenText(slot)}</div>` : ""}
      <button class="btn" data-upq="${esc(it.id)}">보고 결정하기</button></div></div>`;
}
function hubChannel(c) {
  const p = (CPLAN?.channels || {})[c.key] || {}, n = (v) => v == null ? "–" : Number(v).toLocaleString(), linked = upLinked(c.key);
  const items = (UPQ.items || []).filter((i) => chOf(i) === c.key), ready = items.filter((i) => ["ready", "failed", "check"].includes(i.status)), bad = ready.filter((i) => i.status !== "ready").length, noted = ready.filter((i) => noteOf(i.id)).length;
  const cell = (label, v) => `<div><span>${label}</span><b>${v}</b></div>`;
  return `<div class="card hub-ch"><div class="row" style="padding:0"><div class="grow"><b class="hub-name">${esc(chName(c.key))}</b><div class="m">${linked === false ? "아직 연결 안 됨" : `올린 영상 ${items.filter((i) => i.status === "uploaded").length}편`}</div></div>
      ${linked === false ? `<button class="btn small" data-ytc="${esc(c.key)}">폰으로 연결</button>` : ""}</div>
    <div class="growth-metrics hub-metrics">${cell("구독자", n(p.subs) + (p.subs_week > 0 ? ` <small>+${n(p.subs_week)}</small>` : ""))}${cell("보통 조회수", n(p.median))}${cell("퍼진 영상", p.compared ? `${p.spread}<small>/${p.compared}편</small>` : "–")}</div>
    ${p.best ? `<div class="m wrap">가장 잘 된 영상: ${esc(p.best.title)} (${n(p.best.views)}회)</div>` : ""}
    ${(p.lessons || []).length ? `<div class="hub-lessons"><b>다음 영상에 해 볼 것</b><ul>${p.lessons.slice(0, 3).map((l) => `<li>${esc(l.text)}<small>${esc(l.why || "")}</small></li>`).join("")}</ul></div>` : ""}
    <div class="btns"><button class="btn small ghost" data-chlist="${esc(c.key)}">올릴 영상 ${ready.length}편${bad ? ` · 문제 ${bad}` : ""}${noted ? ` · 고칠 것 ${noted}` : ""}</button><button class="btn small ghost" data-go="#videos">올린 영상 성적</button></div></div>`;
}
function viewChannels() {
  const chs = hubChannels(), todo = hubTodo();
  const cm = VCOMMENTS.slice(0, 20);
  return `<h1 class="page">채널 관리</h1><p class="sub">${todo ? `오늘 확인할 영상 ${todo}편이에요. 보고 정하기만 하면 돼요.` : "오늘 확인할 영상은 없어요."}</p>
  <div class="hub-grid">${chs.map(hubPick).join("")}</div>
  ${cm.length ? `<div class="section-title"><h2>답할 댓글 ${VCOMMENTS.length}개 · 답 초안</h2></div>${cm.map((c) => `<div class="card hub-cm"><div class="m clamp1">${esc(chName(c.channel))} · ${esc(c.title)}</div>
    ${c.draft ? `<div class="hub-draft wrap">${esc(c.draft)}</div>` : `<div class="m">답 초안은 아직 없어요.</div>`}
    <button class="btn small ghost" data-cmopen="${esc(c.cid)}">${c.draft ? "답 복사하고 댓글 열기" : "댓글 열기"}</button></div>`).join("")}` : ""}
  <div class="section-title"><h2>채널별 성적</h2><button data-upbuild="1">${I("refresh")} 새로 재기</button></div>
  <div class="hub-grid">${chs.map(hubChannel).join("")}</div>
  <p class="note">${CPLAN ? `${ago(CPLAN.updated)}에 계산했어요. ` : "성적은 다음 새로고침 뒤에 떠요. "}퍼진 영상은 조회수 300회를 넘긴 편이고, 올린 지 이틀 지난 영상만 견줘요.</p>`;
}
const noteSheet = (id) => { const it = upItem(id) || {};
  return `<h3>어디를 고칠까요?</h3><p class="sub" style="margin:0">${esc(it.title_edit || it.title || "")}</p>
  <div class="field"><textarea id="noteText" rows="4" maxlength="300" placeholder="예: 목소리가 너무 빨라 / 자막을 위로 올려 줘">${esc(noteOf(id))}</textarea></div>
  <button class="btn" id="noteSave" data-id="${esc(id)}" style="width:100%">고칠 점 저장</button>
  ${noteOf(id) ? `<button class="btn ghost" id="noteClear" data-id="${esc(id)}" style="width:100%;margin-top:8px">메모 지우고 다시 올릴 영상으로</button>` : ""}
  <p class="note">저장하면 추천에서 빠지고, 다음 영상 작업 때 이 메모를 보고 고쳐요. 공개되는 곳에 저장되니 개인 정보는 적지 마세요.</p>`; };
async function saveNote(id, text) {
  if (!token()) return openSheet(noTokenSheet(""));
  const path = `/repos/${REPO}/contents/data/video_notes.json`; document.querySelectorAll("#noteSave,#noteClear").forEach((b) => { b.disabled = true; });
  for (let n = 0; ; n++) {
    try {
      let sha, cur = {};
      try { const f = await gh(`${path}?ref=main&t=${Date.now()}`); sha = f.sha; cur = JSON.parse(decodeURIComponent(escape(atob(f.content.replace(/\n/g, ""))))); }
      catch (e) { if (String(e.message).slice(0, 3) !== "404") throw e; }
      if (text) cur[id] = { note: text, at: new Date().toISOString() }; else delete cur[id];
      await gh(path, { method: "PUT", body: JSON.stringify({ message: `video note: ${id}`, branch: "main", sha, content: btoa(unescape(encodeURIComponent(JSON.stringify(cur, null, 1)))) }) });
      VNOTES = cur; closeSheet(); render(); return toast(text ? "고칠 점을 적어 뒀어요" : "다시 올릴 영상으로 돌렸어요");
    } catch (e) { const c = String(e.message).slice(0, 3);
      if (/^(409|422)$/.test(c) && n < 2) continue;  // 다른 기기가 먼저 저장함 → 다시 읽고 한 번 더
      return openSheet(tokenFixSheet(c)); }
  }
}
document.addEventListener("click", (e) => {
  const q1 = (s) => e.target.closest(s);
  let b = q1("[data-hubmore]"); if (b) { hubMore.add(b.dataset.hubmore); return render(); }
  b = q1("[data-chlist]"); if (b) { uploadChannel = b.dataset.chlist; uploadFilter = "all"; location.hash = "#upload"; return; }
  b = q1("[data-notefor]"); if (b) return openSheet(noteSheet(b.dataset.notefor));
  b = q1("#noteSave"); if (b) { const t = ($("#noteText").value || "").trim(); return t ? saveNote(b.dataset.id, t) : toast("고칠 점을 한 줄 적어 주세요"); }
  b = q1("#noteClear"); if (b) return saveNote(b.dataset.id, "");
  b = q1("#upBook"); if (b) return upGo(b.dataset.id, true);
  b = q1("[data-cmopen]"); if (b) { const c = VCOMMENTS.find((x) => x.cid === b.dataset.cmopen); if (!c) return;
    if (c.draft) navigator.clipboard?.writeText(c.draft).then(() => toast("답을 복사했어요. 댓글에 붙여넣고 보내세요"), () => toast("복사가 안 됐어요. 초안을 길게 눌러 복사해 주세요"));
    window.open(`https://www.youtube.com/watch?v=${encodeURIComponent(c.video_id)}&lc=${encodeURIComponent(c.cid)}`, "_blank", "noopener"); }
});

/* ───────── 화면: 영상 올리기 ───────── */
function viewUpload() {
  return `<h1 class="page">영상 올리기</h1><p class="sub">영상마다 확인하고 '올리기'를 눌러야만 올라가요</p>${upQueueBlock()}`;
}
/* ───────── 화면: 영상 확인 ───────── */
function viewVideos() {  // 대기열은 대시보드와 별도로 조회
  const norm = (t) => String(t || "").replace(/\s+/g, "").toLowerCase();
  const upped = new Set([...(D.videos || []).map((v) => norm(v.title)), ...(UPQ.items || []).filter((i) => i.status === "uploaded").map((i) => norm(i.title_edit || i.title))]);
  const wait = (UPQ.items || []).filter((i) => i.status !== "uploaded");
  const pv = (D.previews || []).filter((p) => !upped.has(norm(p.title)));
  const UPST2 = { ready: "올릴 차례", uploading: "올리는 중", failed: "실패 · 원인 확인", check: "확인 필요" };
  return `<h1 class="page">영상 보기</h1><p class="sub">아직 안 올린 영상만 보여요 · 누르면 바로 재생</p>
  ${wait.length ? `<div class="section-title"><h2>올릴 영상 ${wait.length}편 · 채널별 폴더</h2><a href="#upload">올리기 화면으로</a></div>
    ${folders(wait, (it) => `<button class="vcard tap" type="button" data-upq="${esc(it.id)}">
      <div class="thumb">${it.thumb_url ? `<img loading="lazy" alt="" src="${esc(it.thumb_url)}">` : ""}<span class="badge">${UPST2[it.status] || "올릴 차례"}</span></div>
      <div class="t clamp2">${esc(it.title_edit || it.title)}</div></button>`, "view", true)}` : ""}
  ${pv.length ? `<div class="section-title"><h2>방금 만든 영상 ${pv.length}편</h2></div><div class="pv">${pv.map((p) => `
    <div class="pv-item"><div class="pv-wrap"><video src="previews/${encodeURIComponent(p.file)}" controls playsinline preload="metadata" data-pvfile="${esc(p.file)}"></video></div>
      <div class="t clamp2">${esc(p.title)}</div><div class="m">${esc(p.date)}</div>
      <button class="btn small ghost" style="margin-top:6px;width:100%" data-pin="${esc(p.file)}">고칠 곳 찍기</button></div>`).join("")}</div>
    <p class="sub" style="margin-top:4px">고칠 곳 찍기 → 멈춘 화면에서 고칠 자리를 톡 → 한 줄 메모 · 다음 영상부터 반영돼요</p>` : ""}
  ${!wait.length && !pv.length ? empty("play", "안 올린 영상이 없어요", "새 영상을 만들면 여기에 떠요", { attr: 'data-go="#make"', label: "영상 만들러 가기" }) : ""}
  ${uploadedBlock()}
  <p class="note">위 목록엔 안 올린 영상만 보여요. 올린 영상은 맨 아래 접힌 칸에 따로 모았고, 지운 영상은 없어요.</p>`;
}

/* ───────── 영상 올리기 대기열: 영상마다 민님이 '올리기'를 눌러야만 올라감 ───────── */
const UPST = { ready: ["올릴 차례", "warn"], uploading: ["올리는 중", "warn"], check: ["올라갔는지 확인 필요", "bad"], uploaded: ["올림", ""], failed: ["실패", "bad"] };
function cleanUploadDesc(value) {
  const input = String(value || "");
  const normalized = input.replace(/->/g, "→").replace(/<-/g, "←").replace(/</g, "‹").replace(/>/g, "›").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g,"");
  const enc = new TextEncoder();
  if (enc.encode(normalized).length <= 5000) return normalized;
  let out = "", bytes = 0;
  for (const c of normalized) { const n=enc.encode(c).length; if (bytes+n>5000) break; out+=c; bytes+=n; }
  return out.trimEnd();
}
function upIssue(it) {
  const err = String(it.error || "");
  if (/uploadLimit|exceeded the number of videos|업로드 한도/i.test(err)) return ["채널 업로드 한도", "채널 한도가 풀린 뒤 다시 올려 주세요."];
  if (/invalid.*description|invalidDe|설명란/i.test(err) || cleanUploadDesc(it.description) !== String(it.description || "")) return ["설명란 형식", "교정된 설명을 확인한 뒤 다시 시도하세요. 영상 원본은 그대로입니다."];
  if (/연결 키|로그인 갱신|unauthorized|invalid_grant/i.test(err)) return ["채널 연결", "채널 연결 상태를 확인하세요."];
  if (/영상 파일|download/i.test(err)) return ["영상 파일", "원본 파일 접근 상태를 확인하세요."];
  return ["실행 실패", "기록을 열어 원인을 확인하세요."];
}

const upItem = (id) => (UPQ.items || []).find((i) => i.id === id);
const upSecretFor = (key) => ["UPLOADPOST_API_KEY", "YT_REFRESH_" + key.toUpperCase()];
const upLinked = (key) => {const s=UPCHSTATUS[key]; if(s && s.connected===true && s.can_upload===true) return true; if(s && s.connected===false && !(SECRETS && SECRETS.UPLOADPOST_API_KEY)) return false; return SECRETS ? upSecretFor(key).some(n=>SECRETS[n]) : null;}; // 채널 상태 기록 우선, 키 존재만으로 실시간 업로드 성공을 보장하지 않음
const upDefaultCh = (it) => (UPCH.find((c) => (c.sources || []).includes(it.source)) || UPCH[0] || {}).key || "";
let UPSHARE = null;  // 폰 공유용으로 받아 둔 영상 파일 { id, file }
const SERIES = { dot: "도트 원리", whatif_ko: "만약에 (한국어)", whatif_en: "만약에 (영어)", whatif: "만약에", blocksull: "로블록스 썰", dot_ja: "도트 원리 (일본어판)", body: "몸 상식 과학" };
const seriesName = (src) => SERIES[src] || (UPCH.find((c) => c.key === src) || {}).name || (/^dot_([a-z]{2})$/.test(src || "") ? `도트 원리 (${src.slice(4)}판)` : src || "기타");
const chOf = (it) => it.channel || (UPCH.find((c) => (c.sources || []).includes(it.source)) || {}).key || "";
const chName = (key) => { const c = UPCH.find((x) => x.key === key); return c ? c.name.replace(/\s*\(.*\)\s*$/, "") : key ? key : "올릴 채널 미정"; };
const foldOpen = (k) => store.get("fold_" + k) === "1";
document.addEventListener("toggle", (e) => { const d = e.target; if (d.dataset && d.dataset.fold) store.set("fold_" + d.dataset.fold, d.open ? "1" : ""); }, true);
// 영상들을 채널 폴더 → 시리즈 폴더로 묶어 그린다. card(it)는 한 편을 그리는 함수, grid는 그리드로 감쌀지
function folders(items, card, ns, grid) {
  const byCh = {}; items.forEach((it) => { (byCh[chOf(it)] = byCh[chOf(it)] || []).push(it); });
  const order = UPCH.map((c) => c.key).filter((k) => byCh[k]).concat(Object.keys(byCh).filter((k) => !UPCH.some((c) => c.key === k)));
  return order.map((k) => { const list = byCh[k], bySr = {};
    list.forEach((it) => { (bySr[it.source] = bySr[it.source] || []).push(it); });
    const srs = Object.keys(bySr);
    const inner = srs.map((sr) => { const body = bySr[sr].map(card).join("");
      const wrap = grid ? `<div class="vgrid">${body}</div>` : body;
      return srs.length > 1 ? `<details class="folder sub" data-fold="${ns}-${esc(k)}-${esc(sr)}" ${foldOpen(`${ns}-${k}-${sr}`) ? "open" : ""}><summary>${I("doc")}<b>${esc(seriesName(sr))}</b><span class="cnt">${bySr[sr].length}</span></summary>${wrap}</details>` : wrap; }).join("");
    return `<details class="folder" data-fold="${ns}-${esc(k)}" ${foldOpen(`${ns}-${k}`) ? "open" : ""}><summary>${I("grid")}<span class="grow"><b>${esc(chName(k))}</b><small>${srs.map((sr) => `${esc(seriesName(sr))} ${bySr[sr].length}`).join(" · ")}</small></span><span class="cnt">${list.length}편</span></summary><div class="folder-in">${inner}</div></details>`; }).join("");
}
// 올린 영상: 채널별 조회수·상황 (조회수는 매일 08:40 새로고침 때 Actions가 받아 옴)
function uploadedBlock() {
  const done = (UPQ.items || []).filter((i) => i.status === "uploaded");
  if (!done.length) return "";
  const n = (v) => Number(v || 0).toLocaleString();
  const re = done.filter((i) => i.stats && i.stats.is_short === false);
  const row = (it) => { const st = it.stats || {};
    return `<div class="row"><div class="grow"><div class="t">${esc(it.title_edit || it.title)}</div>
      <div class="m">${st.at ? `조회 ${n(st.views)} · 좋아요 ${n(st.likes)} · 댓글 ${n(st.comments)}` : "조회수 받기 전"}${it.uploaded_at ? " · " + esc(it.uploaded_at.slice(5, 10)) + " 올림" : ""}</div></div>
      ${st.is_short === false ? `<span class="pill bad">쇼츠 아님 · 다시 올리기</span>` : it.publish_at && Date.parse(it.publish_at) > Date.now() ? `<span class="pill accent">${whenText(Date.parse(it.publish_at))} 공개 예약</span>` : st.privacy && st.privacy !== "public" ? `<span class="pill candidate">${st.privacy === "private" ? "비공개" : "일부 공개"}</span>` : ""}
      ${it.youtube_id ? `<a class="pill accent" href="https://${isLong(it) ? "www.youtube.com/watch?v=" : "youtube.com/shorts/"}${encodeURIComponent(it.youtube_id)}" target="_blank" rel="noopener">보기</a>` : ""}</div>`; };
  const byCh = {}; done.forEach((it) => { (byCh[chOf(it)] = byCh[chOf(it)] || []).push(it); });
  const chCards = Object.entries(byCh).map(([k, list]) => { const v = list.reduce((a, i) => a + ((i.stats || {}).views || 0), 0);
    const best = list.slice().sort((a, b) => ((b.stats || {}).views || 0) - ((a.stats || {}).views || 0))[0];
    return `<div class="card"><div class="row" style="padding:0"><div class="grow"><b>${esc(chName(k))}</b><div class="m">${list.length}편 · 총 조회 ${n(v)} · 한 편 평균 ${n(Math.round(v / list.length))}</div>
      ${best && (best.stats || {}).views ? `<div class="m">가장 잘 된 영상: ${esc(best.title_edit || best.title)} (${n(best.stats.views)}회)</div>` : ""}</div></div>
      <div style="margin-top:10px">${list.slice().sort((a, b) => ((b.stats || {}).views || 0) - ((a.stats || {}).views || 0)).map(row).join("")}</div></div>`; }).join("");
  const last = done.map((i) => (i.stats || {}).at).filter(Boolean).sort().pop();
  return `<details class="more-box" data-fold="uploaded" ${foldOpen("uploaded") ? "open" : ""}><summary>올린 영상 ${done.length}편 · 조회수와 상황 <span>${re.length ? `쇼츠로 안 잡힌 영상 ${re.length}편` : last ? `조회수 ${ago(last)} 기준` : "조회수는 다음 새로고침 뒤에 떠요"}</span></summary>
    ${re.length ? `<div class="card alert"><b>쇼츠로 안 잡힌 영상 ${re.length}편</b><div class="m wrap">세로 쇼츠가 아니라 일반 영상으로 올라가서 쇼츠 피드에 안 떠요. 표시만 해 뒀어요. 다시 올릴지는 영상마다 정하면 돼요.</div></div>` : ""}
    ${chCards}</details>`;
}
function upQueueBlock() {
  const all = UPQ.items || [], wait = all.filter((i) => i.status !== "uploaded"), done = all.filter((i) => i.status === "uploaded");
  const card = (it) => { const [lb, dot] = UPST[it.status] || UPST.ready;
    return `<div class="card up-card"><div class="row" style="padding:0;gap:10px">
      ${it.thumb_url ? `<img src="${esc(it.thumb_url)}" alt="" loading="lazy" style="width:54px;height:96px;object-fit:cover;border-radius:8px">` : ""}
      <div class="grow"><div class="t clamp2">${esc(it.title_edit || it.title)}</div>
      <div class="m"><span class="dot ${dot}"></span>${lb} · ${esc(seriesName(it.source))}</div>
      ${noteOf(it.id) ? `<span class="pill candidate">고칠 점 있음</span>` : ""}${it.status === "failed" ? `<div class="m" style="color:var(--bad,#d33)"><b>${esc(upIssue(it)[0])}</b> · ${esc(upIssue(it)[1])}</div>${it.error ? `<details><summary class="m">실패 기록</summary><div class="m wrap">${esc(it.error)}</div></details>` : ""}` : cleanUploadDesc(it.description) !== String(it.description || "") ? '<span class="pill candidate">설명란 교정 필요</span>' : ""}
      ${it.status === "failed" && /연결 키/.test(it.error || "") ? `<button class="btn small" style="margin-top:6px" data-ytc="${esc(it.channel || chOf(it))}">폰으로 채널 연결</button>` : ""}
      ${it.locked_private ? `<div class="m">구글 심사 전이라 비공개로 올라갔어요</div>` : ""}
      ${it.youtube_url ? `<a class="m" href="${esc(it.youtube_url)}" target="_blank" rel="noopener">유튜브에서 보기</a>` : ""}</div></div>
      ${it.status === "uploaded" ? "" : it.status === "uploading" ? `<button class="btn small ghost" style="margin-top:8px;width:100%" disabled>결과 대기 · 새로고침</button>` : `<button class="btn small" style="margin-top:8px;width:100%" data-upq="${esc(it.id)}">확인하고 올리기</button>`}</div>`; };
  const failAll = wait.filter(i=>i.status==="failed"), readyAll=wait.filter(i=>i.status==="ready"), runningAll=wait.filter(i=>i.status==="uploading");
  const channels = [...new Set(wait.map(chOf))];
  if(uploadChannel!=="all" && !channels.includes(uploadChannel)) uploadChannel="all";
  const visible = wait.filter(i=>(uploadFilter==="all" || i.status===uploadFilter || (uploadFilter==="other" && !["failed","ready","uploading"].includes(i.status))) && (uploadChannel==="all" || chOf(i)===uploadChannel));
  const fail = visible.filter(i=>i.status==="failed"), ready=visible.filter(i=>i.status==="ready"), running=visible.filter(i=>i.status==="uploading");
  const other=visible.filter(i=>!["failed","ready","uploading"].includes(i.status));
  return `<div class="kpis"><div class="card kpi"><div class="lbl">업로드 대기</div><div class="num">${readyAll.length}</div></div><div class="card kpi"><div class="lbl">실패</div><div class="num ${failAll.length ? "neg" : ""}">${failAll.length}</div></div><div class="card kpi"><div class="lbl">올리는 중</div><div class="num">${runningAll.length}</div></div><div class="card kpi"><div class="lbl">업로드 기록</div><div class="num">${done.length}</div></div></div>
  <div class="section-title"><h2>올릴 영상 ${wait.length}편</h2><button data-upbuild="1">${I("refresh")} 대기열 갱신</button></div>
  <div class="filter-bar"><label>상태 <select id="uploadFilter">${[["all","전체"],["failed","실패"],["ready","제작 완료"],["uploading","전송 중"],["other","기타"]].map(([key,name])=>`<option value="${key}" ${uploadFilter===key?"selected":""}>${name}</option>`).join("")}</select></label><label>채널 <select id="uploadChannel"><option value="all">모든 채널</option>${channels.map(key=>`<option value="${esc(key)}" ${uploadChannel===key?"selected":""}>${esc(chName(key))}</option>`).join("")}</select></label><span class="filter-count">${visible.length} / ${wait.length}편 표시</span></div>
  ${fail.length ? `<div class="section-title"><h2>먼저 확인할 실패 ${fail.length}편</h2></div><div class="chips failure-summary">${Object.entries(fail.reduce((a,i)=>{ const k=upIssue(i)[0];a[k]=(a[k]||0)+1;return a;},{})).map(([k,v])=>`<span class="pill bad">${esc(k)} ${v}편</span>`).join("")}</div>${folders(fail,card,"up-fail")}` : ""}
  ${ready.length ? `<div class="section-title"><h2>제작 완료 · 업로드 대기 ${ready.length}편</h2></div>${folders(ready,card,"up-ready")}` : ""}
  ${running.length ? `<div class="section-title"><h2>전송 중 ${running.length}편</h2></div>${folders(running,card,"up-running")}` : ""}
  ${other.length ? folders(other,card,"up-other") : ""}
  ${!visible.length ? `<div class="card empty"><b>${REFRESH_ERRORS.includes("영상 대기열") ? "대기열을 확인하지 못했어요." : wait.length ? "선택한 조건에 맞는 영상이 없어요." : "올릴 영상이 없어요."}</b>${wait.length ? "상태나 채널 선택을 바꿔 주세요." : "새 영상이 만들어지면 여기 표시됩니다."}</div>` : ""}
    <p class="sub"><a href="#" data-uphelp="1">채널 연결하는 법</a></p>`;
}
function upSheet(id) {
  const it = upItem(id); if (!it) return "<h3>영상을 찾지 못했어요</h3>";
  const def = it.channel || upDefaultCh(it), busy = ["uploaded","uploading"].includes(it.status), slot = upLinked(def) === true ? nextSlot(def) : 0;
  const chBtns = UPCH.filter((c) => it.status !== "check" || c.key === def).map((c) => { const l = upLinked(c.key);
    return `<button class="pill${c.key === def ? " accent" : ""}" data-upch="${esc(c.key)}">${esc(c.name)}${l === false ? " · 연결 안 됨" : ""}</button>`; }).join("");
  return `<h3>올리기 전 확인</h3>
  <video src="${esc(it.video_url)}" ${it.thumb_url ? `poster="${esc(it.thumb_url)}"` : ""} controls playsinline preload="none" style="width:100%;max-height:60vh;border-radius:12px;background:#000"></video>
  ${madeBy(it)}
  ${["failed", "check"].includes(it.status) ? `<div class="card alert"><b>${it.status === "check" ? "올라갔는지 확인이 필요해요" : `지난번에 못 올라갔어요: ${esc(upIssue(it)[0])}`}</b><div class="m wrap">${it.status === "check" ? "다시 누르면 채널부터 찾아보고, 없을 때만 올려요." : esc(upIssue(it)[1])}</div></div>` : ""}
  <div class="field"><label>제목</label><input id="upTitle" maxlength="100" ${it.status === "check" ? "readonly" : ""} value="${esc(it.title_edit || it.title)}"></div>
  <div class="field"><label>설명 · ${new TextEncoder().encode(cleanUploadDesc(it.description)).length} / 5000바이트</label>
    ${cleanUploadDesc(it.description) !== String(it.description || "") ? '<p class="note">유튜브 제한에 맞게 금지 기호를 바꾸고 길이를 줄였어요. 아래 설명으로 업로드됩니다.</p>' : ""}
    <div class="card md" style="max-height:160px;overflow:auto;white-space:pre-wrap">${esc(cleanUploadDesc(it.description) || "(없음)")}</div></div>
  <div class="field"><label>태그</label><div class="m">${(it.tags || []).map((t) => "#" + esc(t)).join(" ") || "(없음)"}</div></div>
  <div class="field"><label>설정</label><div class="m">공개 · 아동용 아님 · AI 제작 표시 켬${isLong(it) ? " · 긴 영상" : ""}</div></div>
  ${noteOf(it.id) ? `<div class="card alert"><b>고칠 점을 적어 둔 영상이에요</b><div class="m wrap">${esc(noteOf(it.id))}</div></div>` : ""}
  <div class="field"><label>올릴 채널</label><div class="chips" id="upChSeg">${chBtns || '<span class="m">채널 목록이 없어요</span>'}</div></div>
  ${busy ? "" : `<button class="btn" id="upBook" data-id="${esc(it.id)}" data-slot="${slot}" style="width:100%;margin-bottom:8px" ${slot ? "" : "hidden"}>${slot ? whenText(slot) : ""}에 공개로 올리기</button>`}
  <button class="btn ${busy || !slot ? "" : "ghost"}" id="upGo" data-id="${esc(it.id)}" style="width:100%" ${busy?"disabled":""}>${it.status==="uploading"?"결과 대기":it.status==="uploaded"?"이미 올린 영상":"지금 바로 공개로 올리기"}</button>
  ${it.status === "uploaded" ? "" : `<button class="btn ghost" data-notefor="${esc(it.id)}" style="width:100%;margin-top:8px">고쳐 주세요</button>`}
  <button class="btn ghost" id="upShare" data-id="${esc(it.id)}" style="width:100%;margin-top:8px">폰 유튜브 앱으로 직접 올리기</button>
  <p class="note">누른 이 한 편만 올라가요. 시간이 적힌 버튼은 지금 올려 두고 그 시각에 공개돼요. 같은 영상은 두 번 올라가지 않아요.</p>`;
}
const upHelpSheet = () => { const pend = ytcGet();
  return `<h3>채널 연결하는 법</h3>
  <p class="sub" style="margin:0">채널마다 한 번만 하면 돼요. 연결된 채널은 '연결됨'으로 보여요.</p>
  ${pend && pend.url ? `<div class="card alert" style="margin-top:12px"><b>${esc(chName(pend.ch))} 연결이 중간에 멈춰 있어요</b>
    <button class="btn" data-ytcresume="1" style="width:100%;margin-top:10px">이어서 하기</button></div>` : ""}
  <div class="section-title"><h2>폰으로 연결 (PC 없어도 돼요)</h2></div>
  <div class="card">${UPCH.map((c) => { const l = upLinked(c.key);
    return `<div class="row"><div class="grow"><div class="t">${esc(chName(c.key))}</div><div class="m">${l === true ? "연결됨" : l === false ? "아직 연결 안 됨" : "연결 상태 확인 못 함"}</div></div>
      <button class="btn small${l === true ? " ghost" : ""}" data-ytc="${esc(c.key)}">${l === true ? "다시 연결" : "폰으로 연결"}</button></div>`; }).join("")}</div>
  <p class="note">구글 로그인 → 채널 고르고 허용 → 뜨는 주소를 복사해 붙여넣기 → 키는 자동으로 GitHub 금고에 들어가요.</p>
  <details class="more-box"><summary>PC로 연결하기 <span>PC가 있을 때</span></summary>
  <ol class="steps-ol">
  <li><b>PC에서:</b> 링크 메인 저장소 tools/google_login 폴더의 ${UPCH.filter((c) => c.sources && c.sources.length).map((c) => `<b>google_login_${esc(c.key)}.bat</b>`).join(", ")} 더블클릭 → 브라우저에서 그 채널 선택 → 허용</li>
  <li>키는 GitHub에 자동 저장돼요. 자동 저장이 안 되면 창에 나온 값을 ${UPCH.map((c) => `<button class="btn small ghost" data-sec="YT_REFRESH_${esc(c.key.toUpperCase())}">YT_REFRESH_${esc(c.key.toUpperCase())}</button>`).join(" ")} 에 붙여넣기</li>
  </ol></details>
  <p class="note">새 채널은 하루에 올릴 수 있는 편수가 적어요. 한도에 걸리면 다음 날 다시 올리면 돼요. 폰 유튜브 앱으로 직접 올리기는 연결 없이 언제나 돼요.</p>`; };

/* ───────── 폰만으로 채널 연결: Actions(yt-connect)가 구글 로그인 주소·키를 이 폰만 열 수 있게 봉인해 돌려줌 ───────── */
const ytcGet = () => { try { return JSON.parse(store.get("ytconnect") || "null"); } catch { return null; } };
const ytcSet = (v) => store.set("ytconnect", v ? JSON.stringify(v) : "");
const b64e = (u8) => { let x = ""; u8.forEach((b) => { x += String.fromCharCode(b); }); return btoa(x); };
const b64d = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
function sealOpen(sealed, pkB64, skB64) {  // libsodium sealed box 열기 (putSecret과 같은 방식의 반대)
  const c = b64d(sealed), epk = c.slice(0, 32), box = c.slice(32), pk = b64d(pkB64);
  const m = nacl.box.open(box, blake2b(new Uint8Array([...epk, ...pk]), null, 24), epk, b64d(skB64));
  if (!m) throw new Error("열기 실패");
  return JSON.parse(new TextDecoder().decode(m));
}
async function ytcRun(step, P, code = "") {
  await gh(`/repos/${REPO}/actions/workflows/yt-connect.yml/dispatches`, { method: "POST",
    body: JSON.stringify({ ref: "main", inputs: { step, channel: P.ch, pk: P.pk, req: P.req, code } }) });
  for (let n = 0; n < 40; n++) {  // 보통 40초~1분 30초
    await wait(5000);
    try { const f = await gh(`/repos/${REPO}/contents/data/yt_connect.json?ref=main&t=${Date.now()}`);
      const j = JSON.parse(decodeURIComponent(escape(atob(f.content.replace(/\n/g, "")))));
      if (j.req === P.req && j.step === step) return j; } catch { /* 아직 없음 */ }
  }
  throw new Error("시간 초과");
}
const ytcWaitSheet = (t) => `<h3>${esc(t)}</h3><div class="skeleton" style="height:8px"></div><p class="note">1분쯤 걸려요. 이 화면을 그대로 두세요.</p>`;
const ytcCodeSheet = (P) => `<h3>${esc(chName(P.ch))} 연결 · 2단계</h3>
  <ol class="steps-ol">
  <li>아래 <b>구글 로그인 열기</b>를 누르고, <b>${esc(chName(P.ch))}</b> 채널(계정)을 골라 <b>허용</b>을 눌러요.</li>
  <li>'사이트에 연결할 수 없음' 같은 화면이 떠도 정상이에요. <b>주소창의 주소(localhost로 시작)를 길게 눌러 전체 복사</b>해요.</li>
  <li>이 앱으로 돌아와 아래 칸에 붙여넣고 <b>연결 마치기</b>를 눌러요.</li></ol>
  <a class="btn" href="${esc(P.url)}" target="_blank" rel="noopener" style="width:100%">구글 로그인 열기</a>
  <div class="field"><label>복사한 주소 붙여넣기</label><textarea id="ytcCode" rows="3" placeholder="http://localhost/?state=...&code=..."></textarea></div>
  <button class="btn" id="ytcFinish" style="width:100%">연결 마치기</button>
  <button class="btn ghost" data-ytc="${esc(P.ch)}" style="width:100%;margin-top:8px">처음부터 다시</button>
  <p class="note">구글이 '확인되지 않은 앱'이라고 하면 '고급' → '이동'을 누르면 돼요. 주소 속 코드는 몇 분 안에 한 번만 쓸 수 있어요.</p>`;
async function ytcStart(ch) {
  if (!token()) return openSheet(noTokenSheet(""));
  openSheet(ytcWaitSheet("권한 확인 중"));
  await refreshSecrets();
  if (SECRETS === null) return openSheet(secretPermSheet());
  try {
    await loadJs("vendor/nacl-fast.min.js"); await loadJs("vendor/blake2b.js");
    const kp = nacl.box.keyPair();
    const P = { ch, req: "c" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), pk: b64e(kp.publicKey), sk: b64e(kp.secretKey) };
    ytcSet(P);
    openSheet(ytcWaitSheet(`${chName(ch)} 구글 로그인 주소 만드는 중`));
    const r = await ytcRun("start", P);
    if (!r.ok) { ytcSet(null); return openSheet(`<h3>연결 준비 실패</h3><p class="note">${esc(r.error || "")}</p>`); }
    P.url = sealOpen(r.sealed, P.pk, P.sk).url; ytcSet(P);
    openSheet(ytcCodeSheet(P));
  } catch (e) {
    const c = String(e.message).slice(0, 3);
    openSheet(/^(401|403|404)$/.test(c) ? tokenFixSheet(c) : `<h3>잠시 후 다시 해 주세요</h3><p class="note">${esc(e.message)}</p>`);
  }
}
async function ytcFinish() {
  const P = ytcGet(); if (!P || !P.url) return toast("처음부터 다시 해 주세요");
  const txt = ($("#ytcCode").value || "").trim();
  const m = /[?&]code=([^&#\s]+)/.exec(txt);
  if (!m) return toast("'code=' 가 들어 있는 주소 전체를 붙여넣어 주세요");
  openSheet(ytcWaitSheet("구글 키 받아서 금고에 넣는 중"));
  try {
    await loadJs("vendor/nacl-fast.min.js"); await loadJs("vendor/blake2b.js");
    const r = await ytcRun("finish", P, decodeURIComponent(m[1]));
    if (!r.ok) { P.url = ""; ytcSet(null); return openSheet(`<h3>연결 실패</h3><p class="note">${esc(r.error || "")}</p><button class="btn" data-ytc="${esc(P.ch)}" style="width:100%">처음부터 다시</button>`); }
    const v = sealOpen(r.sealed, P.pk, P.sk);
    await putSecret("YT_REFRESH_" + P.ch.toUpperCase(), v.refresh_token);
    ytcSet(null); await refreshSecrets();
    openSheet(`<h3>${esc(chName(P.ch))} 연결 완료</h3><p class="note">구글에서 고른 채널: <b>${esc(v.channel_title || "(이름 확인 못 함)")}</b>. 이름이 다르면 '다시 연결'로 맞는 채널을 골라 주세요.</p>
      <button class="btn" data-go="#channels" style="width:100%">채널 관리로 가기</button>`);
  } catch (e) {
    const c = String(e.message).slice(0, 3);
    openSheet(c === "403" || c === "404" ? secretPermSheet() : `<h3>잠시 후 다시 해 주세요</h3><p class="note">${esc(e.message)}</p>`);
  }
}
document.addEventListener("click", (e) => {
  const y = e.target.closest("[data-ytc]"); if (y) { e.preventDefault(); return ytcStart(y.dataset.ytc); }
  if (e.target.closest("[data-ytcresume]")) { const P = ytcGet(); return P && P.url ? openSheet(ytcCodeSheet(P)) : null; }
  if (e.target.id === "ytcFinish") return ytcFinish();
});
function paintBook(ch) {  // 예약 버튼 글자와 보낼 시각을 늘 같게
  const bk = $("#upBook"), t = ch && upLinked(ch) === true ? nextSlot(ch) : 0; if (!bk) return 0;
  bk.hidden = !t; bk.dataset.slot = t; bk.textContent = t ? `${whenText(t)}에 공개로 올리기` : ""; $("#upGo")?.classList.toggle("ghost", !!t); return t;
}
async function upGo(id, book) {
  const it = upItem(id), ch = ($("#upChSeg .accent") || {}).dataset?.upch || upDefaultCh(it || {});
  if (!it || !ch) return toast("채널을 골라 주세요");
  if (it.status==="uploaded" || it.status==="uploading" || UP_PENDING.has(id)) return toast("이미 올렸거나 결과를 기다리는 중이에요");
  if (!token()) return openSheet(noTokenSheet(""));
  const title = ($("#upTitle").value || "").trim();
  if (!title) return toast("제목을 적어 주세요");
  const bk = $("#upBook"), slot = book ? Number(bk.dataset.slot) : 0;  // 버튼에 적힌 바로 그 시각만 보냄
  if (book && (!slot || slot !== nextSlot(ch))) {
    return toast(paintBook(ch) ? "시간이 바뀌었어요. 새 시간을 보고 다시 눌러 주세요" : "추천 시각을 찾지 못했어요. 지금 올리기를 눌러 주세요"); }
  const btn = $(book ? "#upBook" : "#upGo"); document.querySelectorAll("#upGo,#upBook").forEach((b) => { b.disabled = true; }); btn.textContent = "보내는 중…";
  UP_PENDING.set(id,{at:Date.now(),channel:ch,...(slot?{publish:slot}:{})}); let dispatchStarted=false;
  try {
    if (title !== (it.title_edit || it.title)) {  // 제목을 고쳤으면 대기열에 먼저 저장
      const f = await gh(`/repos/${REPO}/contents/data/upload_queue.json?ref=main`);
      const qd = JSON.parse(decodeURIComponent(escape(atob(f.content.replace(/\n/g, "")))));
      const x = qd.items.find((i) => i.id === id); if (x) x.title_edit = title;
      await gh(`/repos/${REPO}/contents/data/upload_queue.json`, { method: "PUT", body: JSON.stringify({ message: `upload queue: 제목 수정 ${id}`,
        content: btoa(unescape(encodeURIComponent(JSON.stringify(qd, null, 1)))), branch: "main", sha: f.sha }) });
    }
    dispatchStarted=true;
    await gh(`/repos/${REPO}/actions/workflows/yt-upload.yml/dispatches`, { method: "POST",
      body: JSON.stringify({ ref: "main", inputs: { action: "upload", item: id, channel: ch, ...(slot ? { publish_at: new Date(slot).toISOString().replace(".000Z", "Z") } : {}) } }) });
    it.status = "uploading"; it.channel = ch; closeSheet(); render();
    toast(slot ? `${whenText(slot)} 공개로 보냈어요. 1~3분 뒤 새로고침하면 결과가 떠요` : "올리기 시작 — 1~3분 뒤 새로고침하면 결과가 떠요");
  } catch (e) { const code=String(e.message).slice(0,3);
    if(!dispatchStarted || /^(401|403|404|409|422)$/.test(code))UP_PENDING.delete(id);
    else {it.status="uploading";render();return openSheet(`<h3>접수 여부 확인 필요</h3><p class="note">네트워크 오류로 요청 접수 여부를 확정할 수 없어요. 중복 업로드를 막기 위해 우선 결과를 조회하세요.</p>`);}
    if (code==="409") openSheet(`<h3>다른 작업이 대기열을 수정했어요</h3><p class="note">실행 요청이 접수되지 않았어요. 다시 불러온 뒤 제목과 채널을 확인해 주세요.</p><button class="btn" data-go="#upload">대기열로 돌아가기</button>`);
    else if(code==="422") openSheet(`<h3>업로드 요청 형식 오류</h3><p class="note">워크플로 입력과 해당 영상 ID를 확인해 주세요. 성공으로 기록하지 않았습니다.</p>`);
    else openSheet(tokenFixSheet(code)); }
}
async function upShare(id) {
  const it=upItem(id), b=$("#upShare"); if(!it||!b)return;
  const title=($("#upTitle")?.value || it.title_edit || it.title);
  const text=title+"\n\n"+cleanUploadDesc(it.description);
  // 2차 클릭은 파일 공유를 바로 시작한다. 클립보드 await 때문에 사용자 제스처가 만료되지 않도록 한다.
  if(UPSHARE && UPSHARE.id===id) {
    let can=false;
    try{can=!!navigator.canShare && navigator.canShare({files:[UPSHARE.file]});}catch{}
    if(can && navigator.share) {
      try{await navigator.share({files:[UPSHARE.file],title,text});toast("유튜브 앱에서 제목·설명과 공개 여부를 확인하세요");return;}
      catch(e){if(e.name==="AbortError")return;toast("공유가 지원되지 않아 파일 저장을 시도합니다");}
    }
    const url=URL.createObjectURL(UPSHARE.file),a=document.createElement("a");a.href=url;a.download=UPSHARE.file.name;a.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);toast("파일 저장을 요청했어요 — 유튜브 앱에서 직접 올려 주세요");return;
  }
  b.disabled=true;b.textContent="영상 받는 중…";
  try{
    const copied=navigator.clipboard?.writeText(text).then(()=>true,()=>false);
    const r=await fetch(it.video_url);if(!r.ok)throw Error(String(r.status));
    const blob=await r.blob();if(blob.size<10000 || (blob.type && !/^(video\/|application\/octet-stream)/.test(blob.type)))throw Error("영상 파일 확인 필요");
    UPSHARE={id,file:new File([blob],(it.id||"video")+".mp4",{type:"video/mp4"})};
    b.disabled=false;b.textContent="유튜브 앱으로 보내기 (한 번 더 누르기)";
    toast(await copied?"제목·설명 복사 완료 · 한 번 더 누르세요":"제목·설명 자동 복사 불가 · 영상 공유는 가능");
  }catch{b.disabled=false;b.textContent="폰 유튜브 앱으로 직접 올리기";toast("영상을 받지 못했어요 — 원본과 연결 상태 확인 필요");}
}
async function upBuild() {
  if (!token()) return openSheet(noTokenSheet(""));
  try { await gh(`/repos/${REPO}/actions/workflows/yt-upload.yml/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main", inputs: { action: "build", item: "", channel: "" } }) });
    toast("대기열 새로고침 중 — 1분 뒤 화면을 당겨 새로고침하세요"); } catch (e) { openSheet(tokenFixSheet(String(e.message).slice(0, 3))); }
}

/* ───────── 화면: 판매·주문 / 파이프라인 ───────── */
function viewSales() {
  if (D.empty) return `<div class="skeleton"></div>`;
  return `<h1 class="page">판매·주문</h1><p class="sub">판매 글 복사 · 주문이 오면 납품본을 AI가 만들어요</p>
  <div class="cols"><div class="col">
  <div class="card money-card"><div class="t">크몽에서 바로 팔기 (판매 글 5개 준비 완료)</div>
    <div class="m wrap">리뷰 답글 · 외국인 안내문 번역 · 블로그 원고 · 상세페이지 · 전자책 — 제목·가격·설명은 복사 버튼, 썸네일은 길게 눌러 저장</div>
    <button class="btn" data-open="kmong" style="margin-top:10px;width:100%">판매 글 열기</button></div>
  <div class="card money-card"><div class="t">Agensi에서 스킬 팔기 (해외 · 판매가의 70%)</div>
    <div class="m wrap">우리 시스템에서 직접 만든 스킬 4개 포장 완료 — 쇼츠 자동화 $19 · AI 실사 드라마 $29 · 사업 생존 테스트 $15 · 훅 채점기 $9 · 답장 메일 포함</div>
    <button class="btn" data-open="agensi" style="margin-top:10px;width:100%">판매 키트 열기</button></div>
  </div><div class="col">
  <div class="card"><div class="t">주문 들어오면 (결과물은 AI가 만들어요)</div>
    <div class="chips" id="odSvc">${[["review", "리뷰 답글"], ["translate", "안내문 번역"], ["blog", "블로그 원고"], ["detail", "상세페이지"], ["ppt", "PPT 원고"]]
      .map(([k, v], i) => `<button class="pill ${i ? "" : "accent"}" data-svc="${k}">${v}</button>`).join("")}</div>
    <textarea id="odReq" rows="6" style="width:100%;margin-top:10px" placeholder="고객이 보낸 요청을 그대로 붙여넣기 (예: 리뷰 30개, 가게 이름, 원하는 말투 / 번역할 안내문과 언어)"></textarea>
    <button class="btn" id="odBtn" style="margin-top:8px;width:100%">납품본 만들기</button>
    <div class="m wrap" style="margin-top:6px">2~3분 뒤 보고서 맨 위에 완성본이 떠요 → 복사해서 고객에게 보내기</div></div>
  </div></div>`;
}
function viewPipes() {
  if (D.empty) return `<div class="skeleton"></div>`;
  return `<h1 class="page">자동 작업</h1><p class="sub">하고 싶은 일을 말하면 매일·매주 알아서 돌아가게 만들어요</p>
  <div class="quick">
    <button class="qbtn" data-cmd="daily" data-label="일일 자동운영"><span class="ico">${I("gear")}</span>하루 자동 운영</button>
    <button class="qbtn" data-cmd="blog" data-label="블로그 글"><span class="ico">${I("pen")}</span>블로그 글</button>
    <button class="qbtn" data-cmd="news" data-label="정보 수집"><span class="ico">${I("news")}</span>트렌드 수집</button>
    <button class="qbtn" data-open="scout"><span class="ico">${I("search")}</span>새 사업 찾기</button>
    <button class="qbtn" data-cmd="biz review" data-label="ROI 리뷰"><span class="ico">${I("chart")}</span>수익 점검</button>
    <button class="qbtn" data-open="addsite"><span class="ico">${I("globe")}</span>사이트 추가</button></div>
  ${(D.channels || []).length ? `<div class="section-title"><h2>올리는 곳</h2></div><div class="card">${D.channels.map((c) => `<div class="row">
    <span class="dot ${c.ready ? "" : "warn"}"></span><div class="grow"><div class="t">${esc(c.name)}</div><div class="m">${c.ready ? "자동 업로드 중" : esc(c.need || "")}</div></div></div>`).join("")}</div>` : ""}
  <div class="section-title"><h2>내 파이프라인</h2><button data-open="newpipe">＋ 만들기</button></div>
  ${(D.pipelines || []).length ? `<div class="list-grid">${D.pipelines.map((pp) => `<div class="card"><div class="row"><div class="grow">
      <div class="t">${esc(pp.title)}</div><div class="m">${{ daily: "매일", weekly: "매주 월", manual: "수동" }[pp.schedule] || ""} · ${pp.steps.length}단계 · 실행 ${pp.runs}회${pp.enabled ? "" : " · 꺼짐"}</div>
      ${pp.viability ? `<div class="m">${pp.viability.pass ? "생존" : "탈락"} · 흑자 확률 ${Math.round(pp.viability.sim.p_profit * 100)}%</div>` : ""}
      ${pp.upgraded_from ? `<div class="m">탈락한 파이프라인을 개선해서 만든 새 버전</div>` : ""}
      ${!pp.enabled && pp.disabled_reason ? `<div class="m">멈춤: ${esc(pp.disabled_reason)}</div>` : ""}</div>
      <button class="btn small" data-cmd="pipeline run ${esc(pp.name)}" data-label="${esc(pp.title)}">실행</button></div>
      <div class="chips">${pp.steps.map((st) => `<span class="pill">${esc(st.command || st.agent)}</span>`).join("")}${(pp.skills_equipped || []).map((k) => `<span class="pill accent">${esc(k.split("←")[1] || k)}</span>`).join("")}</div></div>`).join("")}</div>`
    : empty("flow", "아직 파이프라인이 없어요", "하고 싶은 일을 말하면 팀·스킬·일정까지 알아서 만들어요", { attr: 'data-open="newpipe"', label: "＋ 파이프라인 만들기" })}`;
}

/* ───────── 화면: 도구 (PC 원격 · 모든 서비스) ───────── */
const backMore = `<a class="back" href="#handoff">${I("chev", "flip")} AI·작업</a>`;
const item = (attr, ico, t, m, tail = I("chev", "chev")) => `<div class="row tap" ${attr}><div class="score ic">${I(ico)}</div>
  <div class="grow"><div class="t">${t}</div><div class="m">${m}</div></div>${tail}</div>`;
function viewPc() {
  return `${backMore}<h1 class="page">내 PC로 보내기</h1><p class="sub">${PC() ? "이 PC에서 바로 실행돼요" : `폰 → PC 원격 · PC 마지막 응답 ${PCT.seen ? ago(PCT.seen) : PC_READ_FAILED ? "확인 불가" : "기록 없음"}`}</p>
  <div class="cols"><div class="col"><div class="card">
    ${item('data-pc="render" data-label="PC 영상공장 렌더"', "fac", "영상공장 대기열 렌더", "앱에서 넣은 공포·뉴스·다큐를 PC에서 만들기")}
    ${item('data-pc="insta" data-label="인스타 저장소 확인"', "inbox", "인스타 저장소 확인", "PC의 로그인된 브라우저로 저장 컬렉션 읽고 도구 판정")}
    ${item('data-pc="update" data-label="자비스 업데이트"', "refresh", "자비스 업데이트", "PC 자비스를 최신 버전으로")}
    ${PC() ? item('data-pc="keys" data-label="PC 키 넣기"', "key", "PC 키 넣기", "이 PC 전용 키 파일(.env)을 메모장으로 열기 — 저장소엔 안 올라감") : ""}</div>
    <div class="card"><div class="t">직접 명령 보내기</div>
    <div class="row" style="margin-top:10px"><input id="pcCmd" class="inp" placeholder='PC에서 실행할 명령 (예: film "블랙홀" --aspect 9:16)' style="flex:1">
      <button class="btn small" id="pcCmdBtn">보내기</button></div></div>
    ${PC() ? "" : `<p class="note">버튼을 누르면 PC의 JARVIS 프로그램(JARVIS.bat)이 1분 안에 받아 실행하고 결과가 여기 떠요. PC가 켜져 있어야 해요.</p>`}
  </div><div class="col">
    <div class="section-title" style="margin-top:0"><h2>최근 PC 작업</h2></div>
    ${(PCT.tasks || []).length ? `<div class="card">${(PCT.tasks || []).slice(-8).reverse().map((t) => `<div class="row"><span class="dot ${t.status === "done" ? "" : t.status === "failed" ? "bad" : "warn"}"></span>
      <div class="grow"><div class="t">${esc(t.label)}</div><div class="m">${esc((t.ts || "").slice(5, 16).replace("T", " "))} · ${t.status === "pending" ? "PC 대기 중" : t.status === "running" ? "PC 실행 중" : esc((t.result || "").trim().split("\n").pop().slice(0, 60))}</div></div></div>`).join("")}</div>`
      : empty("pc", "아직 보낸 작업이 없어요", "왼쪽 버튼으로 PC에 일을 보내 보세요")}
  </div></div>`;
}
function viewServices() {
  return `<a class="back" href="#more">${I("chev","flip")} 더보기</a><h1 class="page">바로가기</h1><p class="sub">자비스와 연결된 도구 · 설정 · 바로가기</p>
  <div class="cols"><div class="col"><div class="card">
    ${item('data-open="hubsearch"', "search", "통합 검색", "회사 스킬·프롬프트·에이전트 + skills.sh + 깃허브 + 웹을 한 번에")}
    ${item('data-open="keys"', "key", "키 도우미", "API 키 이름 복사 · 발급 링크 · 폰에서 바로 넣기")}
    ${item('data-open="google"', "link", "구글 연결", "유튜브 · 블로그 1회 연결")}
    ${item('data-open="settings"', "gear", "설정", "토큰 · 테마 · 앱 새 버전")}</div></div>
  <div class="col">${SERVICES.length ? [...new Set(SERVICES.map((x) => x.group))].map((g) => `
    <div class="grp-t">${esc(g)}</div><div class="card">${SERVICES.filter((x) => x.group === g).map((x) =>
      x.go ? item(`data-go="${esc(x.go)}"`, svcIcon(x), esc(x.name), esc(x.desc))
      : x.report ? item(`data-go="#report=${encodeURIComponent(x.report)}"`, "doc", esc(x.name), esc(x.desc))
      : `<a class="row tap" href="${esc(x.url)}" target="_blank" rel="noopener" style="color:inherit;text-decoration:none"><div class="score ic">${I(svcIcon(x))}</div>
        <div class="grow"><div class="t">${esc(x.name)}</div><div class="m">${esc(x.desc)}</div></div>${I("ext", "chev")}</a>`).join("")}</div>`).join("") : ""}</div></div>`;
}
const svcIcon = (x) => (x.go && PAGE[x.go.slice(1)] && PAGE[x.go.slice(1)].icon) || ({ "자비스": "pc", "영상": "film", "사업": "brief", "생활·교육": "team", "도구": "grid" }[x.group]) || "grid";
function videoSheet(k) {
  const v = (D.videos || [])[+k]; if (!v) return "";
  const id = encodeURIComponent(v.id);
  return `<h3 class="wrap">${esc(v.title)}</h3><div class="chips">${v.private ? '<span class="pill candidate">비공개</span>' : '<span class="pill ok">공개</span>'}
    <span class="pill">▶ ${v.views.toLocaleString()}</span><span class="pill">${v.likes}</span>${v.date ? `<span class="pill">${esc(v.date)}</span>` : ""}</div>
    <div class="player${v.private ? " small" : ""}">${v.private ? `<div class="player-msg">비공개 영상은 앱 안에서 재생이 안 돼요<br>아래 버튼으로 유튜브 앱에서 보세요</div>`
      : `<iframe src="https://www.youtube-nocookie.com/embed/${id}?playsinline=1&rel=0" title="영상" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen loading="lazy"></iframe>`}</div>
    ${v.cover ? `<div class="note">표지 문구: ${esc(v.cover.replace(/\n/g, " / "))}</div>` : ""}
    <div class="btns"><a class="btn" href="https://youtube.com/shorts/${id}" target="_blank" rel="noopener">▶유튜브 앱에서</a>
      <a class="btn ghost" href="https://studio.youtube.com/video/${id}/edit" target="_blank" rel="noopener">스튜디오 수정</a></div>`;
}
const storyChanSheet = () => `<h3>AI 실사 드라마 채널 따로 만들기</h3><ol class="steps-ol">
  <li><a target="_blank" rel="noopener" href="https://www.youtube.com/channel_switcher">유튜브 채널 전환</a> → <b>채널 만들기</b> → 이름 정하기 (예: AI 실사 드라마)</li>
  <li>PC에서 <b>C:\\link\\tools\\google_login\\google_login_story.bat</b> 더블클릭</li>
  <li>브라우저에서 <b>방금 만든 드라마 채널</b> 선택 → 허용 → 끝</li></ol>
  <p class="sub">정보 숏츠는 F ai-LAB, 움직이는 AI 드라마는 이 채널로 따로 올라가요. 채널 이름을 정하면 알려주세요(설명란 문구에 넣어요).</p>`;
const newChanSheet = () => `<h3>새 채널 F ai-LAB 연결</h3><ol class="steps-ol">
  <li><a target="_blank" rel="noopener" href="https://www.youtube.com/channel_switcher">유튜브 채널 전환</a> → <b>채널 만들기</b> → 이름 <b>F ai-LAB</b></li>
  <li>PC에서 <b>C:\\link\\tools\\google_login\\google_login_youtube.bat</b> 더블클릭</li>
  <li>브라우저에서 <b>F ai-LAB</b> 선택 → 허용 → 끝 (다음 제작부터 새 채널에 공개)</li></ol>
  <p class="sub">연결 전엔 기존 채널에 비공개로만 올라가요</p>`;
const musicSheet = () => `<h3>배경음악·효과음 등록</h3><ol class="steps-ol">
  <li><a target="_blank" rel="noopener" href="https://studio.youtube.com/">유튜브 스튜디오</a> → 오디오 보관함 → <b>저작자 표시 필요 없음</b> 필터</li>
  <li>음악 10곡 → <b>C:\\link\\audio_src\\music</b>, 효과음 → <b>audio_src\\sfx</b> (이름에 whoosh·pop·ding 있으면 자리 맞춰 들어가요)</li>
  <li>PC에서 <b>C:\\link\\tools\\audio_pack\\audio_pack.bat</b> 더블클릭 → 자동 암호화·업로드</li></ol>
  <p class="sub">공개 저장소라 원본은 암호화해서 올려요 · 지금은 합성 효과음만 들어가요</p>`;

/* ───────── 화면: AI ───────── */
function viewAI() {
  if (D.empty) return `<div class="skeleton"></div>`;
  const days = D.budget.days, max = Math.max(...days.map((d) => d.usd), 0.0001);
  const total = days.reduce((a, d) => a + d.usd, 0);
  const conn = D.providers.filter((p) => p.connected).length;
  return `${backMore}<h1 class="page">AI 연결</h1><p class="sub">${conn}/${D.providers.length}개 연결 · 무료 AI 먼저, 막히면 다음 AI로 자동 전환</p>
  <div class="card"><div class="row"><div class="grow"><div class="m">최근 14일 AI 비용</div>
    <div class="num" style="font-family:var(--display);font-size:22px;font-weight:800">${usd(total)}</div></div>
    <span class="pill accent">오늘 ${usd(D.budget.today)}</span></div>
    <div class="chart">${days.map((d) => `<div class="${d.usd ? "" : "zero"}" style="height:${Math.max(4, (d.usd / max) * 100)}%" title="${esc(d.d)} ${usd(d.usd)}"></div>`).join("")}</div>
    <div class="axis"><span>${esc(days[0].d.slice(5))}</span><span>오늘</span></div></div>
  <div class="section-title"><h2>자동 업로드</h2><button data-open="google">구글 연결 방법</button></div>
  <div class="card">${(D.channels || []).map((c) => `<div class="row"><span class="dot ${c.ready ? "" : "off"}"></span>
    <div class="grow"><div class="t">${esc(c.name)}</div><div class="m">${c.ready ? "자동 업로드 중" : esc(c.need)}</div></div></div>`).join("")}</div>
  <div class="section-title"><h2>연결된 AI</h2><button data-open="keys">키 발급 도우미</button></div>
  <button class="btn ghost" style="margin-bottom:10px" data-cmd="ai check" data-label="연결 점검">연결 점검 (AI마다 실제 호출해서 진단)</button>
  <div class="pgrid">${[...D.providers].sort((a, b) => b.connected - a.connected || b.free - a.free).map((p) => `
    <div class="card prov tap" data-prov="${esc(p.id)}"><span class="dot ${p.connected ? "" : "off"}"></span>
    <div class="grow"><div class="t">${esc(NAMES[p.id] || p.id)}</div><div class="m">${p.connected ? "키 등록됨" : "미연결"} · ${p.free ? "무료" : "유료"}</div>
    ${checkOf(p.id) ? `<div class="m wrap">${esc(checkOf(p.id))}</div>` : ""}</div></div>`).join("")}</div>
  ${D.ai_check && D.ai_check.ts ? `<p class="note">마지막 연결 점검 ${ago(D.ai_check.ts)}</p>` : ""}
  <div class="section-title"><h2>정보 출처 ${(D.sources || []).filter((x) => !x.removed).length}곳</h2><button data-open="addsite">＋ 사이트 추가</button></div>
  <div class="card">${(D.sources || []).filter((x) => !x.removed).slice(0, 8).map((x) => `<div class="row"><div class="grow">
    <div class="t">${esc(x.name)}</div><div class="m">${esc(x.category)} · ${esc(x.origin)} · ${esc(x.added || "")}</div></div>
    ${x.origin !== "기본" ? '<span class="pill ok">자동 추가</span>' : ""}</div>`).join("") || '<div class="m">매일 자동으로 새 사이트를 찾아 추가해요</div>'}</div>
  <div class="section-title"><h2>모델 성적표</h2><button data-open="arena">AI 대결</button></div>
  ${D.models.length ? `<div class="card">${D.models.map((m) => `<div class="row"><div class="grow">
      <div class="t">${esc(m.model)}</div><div class="bar ${m.dropped ? "bad" : ""}"><i style="width:${m.avg * 10}%"></i></div></div>
      <div style="text-align:right"><b>${m.avg}</b><div class="m">${m.n}회</div></div>${m.dropped ? '<span class="pill bad">탈락</span>' : ""}</div>`).join("")}</div>`
    : empty("", "아직 평가 기록이 없어요", "AI 대결을 돌리면 같은 문제로 채점해 순위를 매겨요", { attr: 'data-open="arena"', label: "AI 대결 시작" })}`;
}

function checkOf(id) {  // 'ai check' 결과에서 이 AI 줄 찾기 → "정상 (모델)" / "이유"
  const want = id === "anthropic" ? "claude" : id;
  const r = ((D.ai_check && D.ai_check.rows) || []).find((x) => x.replace(/^✅\s*/, "").toLowerCase().startsWith(want + ":"));
  if (!r) return "";
  const body = r.replace(/^✅\s*/, "").slice(want.length + 1).trim();
  return (r.startsWith("✅") ? "정상 · " : "") + body.slice(0, 90);
}

/* ───────── 화면: 보고서 ───────── */
function viewReports() {
  if (D.empty) return `<div class="skeleton"></div>`;
  const made = D.ideas.filter((i) => i.product);
  return `${backMore}<h1 class="page">결과 보고서</h1><p class="sub">결과만 깔끔하게 — 매일 자동으로 쌓여요</p>
  ${made.length ? `<div class="section-title"><h2>만든 상품</h2></div><div class="card">${made.map((i) => `<div class="row tap" data-idea="${esc(i.id)}">
    <div class="score ic">${I("box")}</div><div class="grow"><div class="t">${esc(i.product.title)}</div><div class="m">${esc(i.id)} · ${esc(i.platform)} · ${esc(i.product.made)}</div></div></div>`).join("")}</div>
    <div class="section-title"><h2>보고서</h2></div>` : ""}
  ${D.reports.length ? `<div class="card">${D.reports.map(reportRow).join("")}</div>` : empty("", "보고서가 아직 없어요", "일일 자동운영을 실행해 보세요", { attr: 'data-cmd="daily" data-label="일일 자동운영"', label: "지금 실행" })}`;
}
async function viewReport(file) {
  const v = $("#view");
  v.innerHTML = `<button class="back" data-go="#reports">‹ 보고서 목록으로</button><div class="skeleton"></div>`;
  try { v.innerHTML = `<button class="back" data-go="#reports">‹ 보고서 목록</button><article class="card md view-enter">${unemoji(md(await fetchText(file)))}</article>`; }
  catch { v.innerHTML += empty("", "보고서를 열 수 없어요", "잠시 후 다시 시도해 주세요"); }
}

/* ───────── 시트들 ───────── */
const commandSheet = () => `<h3>무엇을 할까요?</h3><p class="sub" style="margin:0">CEO AI가 팀에 나눠서 처리하고 결과만 보고해요</p>
  <div class="field"><textarea id="goal" placeholder="예) 일본 BOOTH에서 팔 AI 프롬프트 템플릿 만들어줘"></textarea></div>
  <div class="suggest">${["미국 쇼츠 바이럴 공식 분석", "스마트스토어용 상품 3개 기획", "깃허브에서 쓸만한 마케팅 스킬 찾아 장착", "이번 주 수익 개선 계획"].map((s) =>
    `<button data-fill="${esc(s)}">${esc(s)}</button>`).join("")}</div>
  <div style="margin-top:16px"><button class="btn" id="goBtn">실행</button></div>
  <button class="btn ghost" id="codeBtn" style="width:100%;margin-top:8px">클로드 코드처럼 만들기</button>
  <p class="sub" style="margin:6px 0 0">계획→만들기→실행 검사→고치기를 서로 다른 AI가 나눠 해요. 한도 걸리면 다음 AI로 넘기고, 키는 링크 메인에서 자동으로 찾아요.</p>`;
const scoutSheet = () => `<h3>사업 발굴</h3><p class="sub" style="margin:0">시장별로 30일 안에 첫 매출 가능한 사업을 찾아 채점해요</p>
  <div class="quick" style="margin-top:14px">${(D.markets || ["KR", "US", "JP", "GLOBAL"]).map((m) =>
    `<button class="qbtn" data-cmd="biz scout --market ${esc(m)}" data-label="${esc(m)} 사업 발굴"><span class="ico mk">${esc(m.slice(0, 2))}</span>${esc(m)}</button>`).join("")}</div>`;
const logSheet = (id) => `<h3>매출 · 비용 기록</h3>
  <div class="field"><label>사업</label><select id="lid">${D.ideas.filter((i) => i.status !== "killed").map((i) =>
    `<option value="${esc(i.id)}" ${i.id === id ? "selected" : ""}>${esc(i.id)} · ${esc(i.title)}</option>`).join("") || "<option value=''>진행 중인 사업 없음</option>"}</select></div>
  <div class="field"><label>종류</label><div class="seg" id="ltype"><button class="on" data-v="revenue">매출</button><button data-v="cost">비용</button></div></div>
  <div class="field"><label>금액</label><div style="display:grid;grid-template-columns:1fr 100px;gap:8px">
    <input id="lamt" type="number" inputmode="decimal" placeholder="30000"><select id="lcur"><option>KRW</option><option>USD</option><option>JPY</option><option>EUR</option></select></div></div>
  <div class="field"><label>메모 (선택)</label><input id="lnote" placeholder="첫 판매"></div>
  <div style="margin-top:16px"><button class="btn" id="logBtn">기록하기</button></div>`;
const newAgentSheet = () => `<h3>＋ 새 팀 만들기</h3><p class="sub" style="margin:0">CEO AI가 역할에 맞게 프롬프트와 도구를 설계해요</p>
  <div class="field"><label>팀 이름 (영문)</label><input id="aname" placeholder="tiktok_ops"></div>
  <div class="field"><label>하는 일</label><textarea id="adesc" placeholder="틱톡 계정 운영: 트렌드 분석, 대본, 해시태그"></textarea></div>
  <div style="margin-top:16px"><button class="btn" id="agentBtn">만들기</button></div>`;
const arenaSheet = () => `<h3>AI 대결</h3><p class="sub" style="margin:0">연결된 모든 AI에게 같은 문제를 내고 Claude가 이름을 가린 채 채점해요. 낮은 점수의 AI는 자동 탈락</p>
  <div class="field"><textarea id="arenaTask" placeholder="예) 20대 대상 다이어트 쇼츠 훅 문장 5개"></textarea></div>
  <div style="margin-top:16px"><button class="btn" id="arenaBtn">대결 시작</button></div>`;
const addSiteSheet = () => `<h3>＋ 사이트 추가</h3><p class="sub" style="margin:0">일반 주소를 넣어도 RSS를 자동으로 찾아 검증 후 매일 수집해요. 새 사이트는 매일 자동으로도 추가되고, 일주일 계속 안 되면 자동으로 빠져요</p>
  <div class="field"><input id="siteUrl" type="url" inputmode="url" placeholder="https://example.com"></div>
  <div style="margin-top:16px"><button class="btn" id="siteBtn">추가하기</button></div>`;
const newPipeSheet = () => `<h3>파이프라인 만들기</h3><p class="sub" style="margin:0">하고 싶은 자동화를 말하면 단계 설계 → 필요한 팀 생성 → 깃허브에서 스킬 자동 장착 → 매일/매주 자동 실행까지 해요</p>
  <div class="field"><textarea id="pipeDesc" placeholder="예) 매일 미국 트렌드로 영어 숏츠 1개 만들어 올리고, 주간 성과 보고"></textarea></div>
  <div class="suggest">${["매일 트렌드로 블로그 글 1편 자동 게시", "매주 새 사업 발굴하고 상위 1개 상품까지 제작", "매일 숏츠 1개 제작·업로드하고 성과로 다음 대본 개선"].map((x) => `<button data-fill2="${esc(x)}">${esc(x)}</button>`).join("")}</div>
  <div style="margin-top:16px"><button class="btn" id="pipeBtn">만들기</button></div>`;
const googleSheet = () => `<h3>구글 1회 연결 (유튜브·블로그 자동 업로드)</h3>
  <div class="card" style="margin-top:8px"><div class="t">PC에서 제일 쉬운 방법 (추천)</div><div class="note"><ol>
  <li><a target="_blank" rel="noopener" href="https://console.cloud.google.com/apis/library/youtube.googleapis.com">YouTube Data API</a>·<a target="_blank" rel="noopener" href="https://console.cloud.google.com/apis/library/blogger.googleapis.com">Blogger API</a> <b>사용</b></li>
  <li><a target="_blank" rel="noopener" href="https://console.cloud.google.com/auth/overview">동의 화면</a>: 외부 → 내 이메일 테스트 사용자 → <b>앱 게시</b></li>
  <li><a target="_blank" rel="noopener" href="https://console.cloud.google.com/auth/clients/create">OAuth 클라이언트</a>: <b>데스크톱 앱</b> → JSON 다운로드 → <b>client_secret.json</b></li>
  <li><a target="_blank" rel="noopener" href="https://github.com/${esc(REPO)}/archive/refs/heads/main.zip">프로그램 ZIP 받기</a> → <b>tools/google_login</b> 폴더에 client_secret.json 넣고 <b>google_login.bat</b> 더블클릭 → <b>허용</b></li>
  <li>나온 값 4개를 Secrets에 붙여넣기 (블로그 ID까지 자동으로 찾아줘요)</li></ol></div></div>
  <div class="m" style="margin:12px 2px 4px">또는 휴대폰만으로 (OAuth Playground):</div>
  <div class="note"><ol>
  <li><a target="_blank" rel="noopener" href="https://console.cloud.google.com/projectcreate">구글 클라우드</a>에서 새 프로젝트 → <b>YouTube Data API v3</b>, <b>Blogger API v3</b> 사용 설정</li>
  <li>OAuth 동의 화면: 외부 → 내 이메일을 테스트 사용자로 추가 → <b>게시 상태를 '프로덕션'</b>으로 (7일 만료 방지)</li>
  <li>사용자 인증 정보 → OAuth 클라이언트 ID → <b>웹 애플리케이션</b>, 리디렉션 URI: <b>https://developers.google.com/oauthplayground</b></li>
  <li><a target="_blank" rel="noopener" href="https://developers.google.com/oauthplayground">OAuth Playground</a> → Use your own OAuth credentials → ID·비밀번호 입력 → 범위에
   <b>https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/blogger</b>
   <button class="btn small ghost" data-copy="https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/blogger">범위 복사</button>
   입력 → Authorize → Exchange → <b>Refresh token</b> 복사</li>
  <li><a target="_blank" rel="noopener" href="https://github.com/${esc(REPO)}/settings/secrets/actions/new">Secrets</a>에 <b>GOOGLE_OAUTH_CLIENT_ID</b>, <b>GOOGLE_OAUTH_CLIENT_SECRET</b>, <b>GOOGLE_OAUTH_REFRESH_TOKEN</b>, <b>BLOGGER_BLOG_ID</b>(blogger.com 주소의 blogID 숫자) 저장</li>
  </ol>끝나면 매일 아침 자동으로 숏츠·블로그가 올라가요.</div>
  <button class="btn ghost" style="margin-top:10px" data-open="keys">키 이름 복사·붙여넣기 도우미</button>`;
const KEYS = [
  ["자동 업로드 (가장 중요 · ROI 0% 해결)", [
    ["GOOGLE_OAUTH_CLIENT_ID", "구글 1회 연결 ①", "#google"], ["GOOGLE_OAUTH_CLIENT_SECRET", "구글 1회 연결 ②", "#google"],
    ["GOOGLE_OAUTH_REFRESH_TOKEN", "구글 1회 연결 ③", "#google"], ["BLOGGER_BLOG_ID", "blogger.com 내 블로그 주소의 blogID 숫자", "https://www.blogger.com/"],
    ["YOUTUBE_STORY_REFRESH_TOKEN", "AI 실사 드라마 채널 전용 · PC에서 google_login_story.bat 실행하면 자동 저장", "https://www.youtube.com/channel_switcher"],
    ["YOUTUBE_OAUTH_REFRESH_TOKEN", "새 채널(F ai-LAB) 전용 · PC에서 google_login_youtube.bat 실행하면 자동 저장", "https://www.youtube.com/channel_switcher"]]],
  ["무료 AI (막히면 자동 전환)", [
    ["GEMINI_API_KEY", "Get API key → Create", "https://aistudio.google.com/apikey"], ["GROQ_API_KEY", "Create API Key", "https://console.groq.com/keys"],
    ["CEREBRAS_API_KEY", "API Keys → Generate", "https://cloud.cerebras.ai/"], ["NVIDIA_API_KEY", "무료 · 여러 회사 AI 모델 (생존 테스트 AI 경쟁에 도움)", "https://build.nvidia.com/settings/api-keys"], ["OPENROUTER_API_KEY", "Create Key (무료 모델만 사용)", "https://openrouter.ai/settings/keys"],
    ["MISTRAL_API_KEY", "Create new key (무료 체험 등급)", "https://console.mistral.ai/api-keys"]]],
  ["영상 품질 (무료 · 추천)", [
    ["PEXELS_API_KEY", "고화질 세로 실사 영상 · 무료", "https://www.pexels.com/api/new/"],
    ["PIXABAY_API_KEY", "실사 영상 · 무료 (Pexels 신규 발급 중단 → 이것 추천)", "https://pixabay.com/api/docs/"],
    ["AUDIO_KEY", "배경음악·효과음 · PC에서 audio_pack.bat 실행하면 자동 저장 (유튜브 오디오 보관함)", "https://studio.youtube.com/"],
    ["HF_TOKEN", "사진→움직이는 영상(무료) · huggingface.co 가입 → Settings → Access Tokens → Create(Read)", "https://huggingface.co/settings/tokens"],
    ["POLLINATIONS_TOKEN", "무료 이미지 AI · 로고 없이·더 빠르게 (선택, 없어도 무료로 그림)", "https://auth.pollinations.ai/"],
    ["GEMINI_API_KEY", "AI 영상(Veo: 사진→움직이는 영상)·이미지도 이 키로 · AI Studio 결제 연결하면 스토리 앞 장면을 자동으로 영상화 (월 $5 한도, config에서 조정)", "https://aistudio.google.com/usage"]]],
  ["품질·분석 (선택)", [
    ["ANTHROPIC_API_KEY", "Claude · 유료 · 계획·검수 품질↑ (CLAUDE_API_KEY 이름도 인식)", "https://console.anthropic.com/settings/keys"],
    ["OPENAI_API_KEY", "ChatGPT · 유료 (CHATGPT_API_KEY 이름도 인식)", "https://platform.openai.com/api-keys"],
    ["LLAMA_API_KEY", "Meta AI 라마 공식 API · API Keys → Create", "https://llama.developer.meta.com/"],
    ["YOUTUBE_API_KEY", "YouTube Data API v3 사용 → 사용자 인증 정보 → API 키", "https://console.cloud.google.com/apis/credentials"],
    ["GH_SEARCH_TOKEN", "스킬 자동 검색용 · Public repositories 읽기만", "https://github.com/settings/personal-access-tokens/new"]]],
];
const keysSheet = () => {
  const set = { ...((D && D.keys_set) || {}) };
  if (SECRETS) Object.keys(set).forEach((k) => { set[k] = !!SECRETS[k]; });
  const done = Object.values(set).filter(Boolean).length;
  return `<h3>키 넣기</h3><p class="sub" style="margin:0">키마다 ① 발급 → ② 폰에서 바로 넣기. 등록됨 ${done}/${Object.keys(set).length || 12}${SECRETS ? " (실시간)" : ""}</p>
  ${KEYS.map(([group, rows]) => `<div class="section-title"><h2>${group}</h2></div><div class="card">${rows.map(([name, how, url]) => `
    <div class="row" style="flex-wrap:wrap"><span class="dot ${set[name] ? "" : "off"}"></span>
      <div class="grow"><div class="t" style="font-family:monospace;font-size:13px">${name}</div><div class="m wrap">${set[name] ? `등록됨${SECRETS && SECRETS[name] ? " · " + ago(SECRETS[name]) : ""}` : esc(how)}</div></div>
      ${set[name] ? `<button class="btn small ghost" data-sec="${name}">바꾸기</button>` : `<div style="display:flex;gap:6px;width:100%;margin-top:8px">
        ${url.startsWith("#") ? `<button class="btn small ghost kb" data-open="google">① 방법</button>` : `<a class="btn small ghost kb" target="_blank" rel="noopener" href="${url}">① 발급</a>`}
        <button class="btn small kb" data-sec="${name}">② 폰에서 넣기</button></div>`}</div>`).join("")}</div>`).join("")}
  <p class="note">키는 폰에서 암호화돼 GitHub 금고에 바로 들어가요(채팅·메모·저장소엔 안 남음). 안 되면 <a target="_blank" rel="noopener" href="https://github.com/${esc(REPO)}/settings/secrets/actions/new">GitHub 화면에서 직접 넣기</a></p>`;
};
const noTokenSheet = (text) => `<h3>실행하려면 한 번만 연결해 주세요</h3>
  <p class="note">명령 <b>“${esc(text)}”</b> 을(를) 복사했어요. 지금은 깃허브 앱에서 <b>Run workflow</b>를 눌러 실행할 수 있어요.</p>
  <a class="btn" style="display:block;text-align:center;margin-top:12px" target="_blank" rel="noopener" href="https://github.com/${esc(REPO)}/actions/workflows/mother.yml">깃허브에서 실행</a>
  <button class="btn ghost" style="margin-top:8px" data-open="settings">앱에서 바로 실행하도록 연결</button>`;
const settingsSheet = () => {
  const th = store.get("theme", "auto");
  return `<h3>설정</h3>
  <div class="field"><label>화면 테마</label><div class="seg" id="theme">${[["auto", "자동"], ["dark", "다크"], ["light", "라이트"]].map(([v, l]) =>
    `<button data-v="${v}" class="${th === v ? "on" : ""}">${l}</button>`).join("")}</div></div>
  <div class="field"><label>깃허브 토큰 (앱에서 바로 실행용 · 이 휴대폰에만 저장)</label>
    <input id="tok" type="password" autocomplete="off" placeholder="${token() ? "저장됨 ●●●●" : "github_pat_..."}"></div>
  <div class="btns"><button class="btn" id="tokSave">저장 · 연결 확인</button><button class="btn ghost" id="tokDel">토큰 삭제</button></div>
  <div class="note"><b>토큰 만들기(1분):</b><ol><li><a target="_blank" rel="noopener" href="https://github.com/settings/personal-access-tokens/new">새 토큰 만들기</a> 열기</li>
    <li>Repository access → <b>Only select</b> → <b>${esc(REPO.split("/")[1])}</b></li><li>Permissions → <b>Actions: Read and write</b> + <b>Contents: Read and write</b>(스토리 영상 올리기용)</li><li>생성된 토큰을 위에 붙여넣기</li></ol></div>
  <div class="note"><b>홈 화면에 앱으로 추가:</b> 아이폰은 Safari 공유 버튼 → 홈 화면에 추가 · 안드로이드는 Chrome 메뉴 → 앱 설치</div>
  <button class="btn ghost" style="margin-top:10px" id="appUpdate">앱 새 버전 받기 (화면이 옛날 그대로일 때)</button>
  <div class="note">앱 v${APP_V} · 저장소: <a target="_blank" rel="noopener" href="https://github.com/${esc(REPO)}">${esc(REPO)}</a> · 데이터 ${ago(D && D.updated)}</div>`;
};
const tokenFixSheet = (code) => code === "401"
  ? `<h3>토큰이 맞지 않아요</h3><p class="note">토큰이 만료됐거나 잘못 복사됐어요. 새로 만들어 설정에 다시 붙여넣어 주세요.</p>
     <button class="btn" style="margin-top:12px" data-open="settings">설정 열기</button>`
  : code === "403"
  ? `<h3>토큰 권한이 부족해요</h3><p class="note">토큰은 맞는데 <b>실행 권한</b>이 빠져 있어요. 토큰을 고치면 다시 붙여넣을 필요 없이 바로 돼요.</p>
     <div class="note"><ol><li><a target="_blank" rel="noopener" href="https://github.com/settings/personal-access-tokens">내 토큰 목록</a>에서 만든 토큰 누르기 → <b>Edit</b></li>
     <li>Repository access: <b>Only select repositories</b> → <b>${esc(REPO.split("/")[1])}</b> 선택</li>
     <li>Permissions → Repository permissions → <b>Actions: Read and write</b></li><li>맨 아래 <b>Update</b> → 앱에서 다시 실행</li></ol></div>`
  : `<h3>잠시 후 다시 시도해 주세요</h3><p class="note">깃허브 응답이 원활하지 않아요 (코드 ${esc(code)}).</p>`;
const provSheet = (id) => {
  const p = D.providers.find((x) => x.id === id);
  return `<h3>${esc(NAMES[id] || id)}</h3><div class="chips"><span class="pill ${p.connected ? "ok" : ""}">${p.connected ? "연결됨" : "미연결"}</span><span class="pill">${p.free ? "무료 등급" : "유료"}</span></div>
  <p class="note">${esc(p.note)}</p>${p.connected ? "" : keysSheet().replace("<h3>AI 키 넣는 법</h3>", "")}`;
};

/* ───────── 왼쪽 메뉴 · 아래 탭 · 페이지 탭 · 상태줄 ───────── */
function paintChrome(pg) {
  const badge = (id) => { if (id === "channels") { const n = hubTodo(); return n ? `<em>${n}</em>` : ""; } if (id === "upload") { const n = (UPQ.items || []).filter((i) => ["ready", "failed", "check"].includes(i.status)).length; return n ? `<em>${n}</em>` : ""; }
    if (id === "home" && D && !D.empty && D.errors.length) return `<em class="bad">${D.errors.length}</em>`; return ""; };
  $("#sideNav").innerHTML = GROUPS.map((g) => `<div class="nav-g">${g.pages.length > 1 ? `<div class="nav-h">${g.name}</div>` : ""}
    ${g.pages.filter(([id]) => id !== "more").map(([id, name, icon]) => `<a href="#${id}" class="${pg.id === id ? "on" : ""}" ${pg.id === id ? 'aria-current="page"' : ""}>${I(icon)}<span>${name}</span>${badge(id)}</a>`).join("")}</div>`).join("");
  document.querySelectorAll(".tabs a").forEach((a) => { const active=a.dataset.tab===pg.group.id; a.classList.toggle("on",active); if(active)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current"); });
  document.querySelectorAll(".tabs a").forEach((a) => { const g = GROUPS.find((x) => x.id === a.dataset.tab); if (g && pg.group.id !== g.id) a.href = "#" + groupLanding(g); });
  store.set("last_" + pg.group.id, pg.id);
  const sub = pg.group.pages.length > 1 && !pg.group.hub ? `<div class="subnav-in">${pg.group.pages.map(([id, name]) => `<a href="#${id}" class="${pg.id === id ? "on" : ""}" ${pg.id === id ? 'aria-current="page"' : ""}>${name}</a>`).join("")}</div>` : "";
  if ($("#subnav").innerHTML !== sub) $("#subnav").innerHTML = sub;
  $("#subnav").hidden = !sub;
  const nav=$(".subnav-in"), active=nav?.querySelector(".on");
  if(active && (active.offsetLeft < nav.scrollLeft || active.offsetLeft+active.offsetWidth > nav.scrollLeft+nav.clientWidth)) nav.scrollLeft=Math.max(0,active.offsetLeft-12);
  $("#crumb").innerHTML = pg.group.pages.length>1 && !pg.group.hub ? `<span>${pg.group.name}</span>${I("chev","sep")}<b>${pg.name}</b>` : `<b>${pg.name}</b>`;
  document.title = `${pg.name} · JARVIS`;
  paintStatus();
}
function paintStatus() {
  const el = $("#statusbar"); if (!el) return;
  if (!D || D.empty) { el.innerHTML = `<span><span class="dot warn"></span>${D?.empty ? "대시보드 확인 불가" : "데이터 불러오는 중"}</span>`; return; }
  const conn = D.providers.filter((p) => p.connected).length, errs = D.errors.length;
  const failed = (UPQ.items || []).filter(i=>["failed","check"].includes(i.status)).length;
  const handoffIssues = Object.values(HANDOFF?.jobs || {}).filter(v=>["failed","blocked"].includes(v.status)).length;
  const problem = errs ? `작업 오류 ${errs}건` : failed ? `업로드 오류 ${failed}건` : handoffIssues ? `인계 문제 ${handoffIssues}건` : "";
  const target = errs ? "#home" : failed ? "#upload" : handoffIssues ? "#handoff" : "#home";
  el.innerHTML = `<button data-go="${target}"><span class="dot ${problem ? "bad" : REFRESH_ERRORS.length || !conn ? "warn" : ""}"></span>${problem || (REFRESH_ERRORS.length ? "일부 데이터 확인 불가" : conn ? "기록상 오류 없음" : "AI 미연결")}</button>
    <button data-go="#ai">AI ${conn}/${D.providers.length}</button>
    <button data-go="#pc">PC ${PC() ? "이 PC" : PC_READ_FAILED ? "조회 실패" : PCT.seen ? ago(PCT.seen) : "기록 없음"}</button>
    <span class="grow"></span>
    <span>데이터 ${ago(D.updated)}</span><span>${token() ? "토큰 저장됨" : "토큰 미설정"}</span><span>UI 42</span>`;
}

/* ───────── 명령 팔레트 (Ctrl+K): 모든 화면·명령을 이름으로 찾아 실행 ───────── */
function paletteItems() {
  const go = GROUPS.flatMap((g) => g.pages.map(([id, name, icon]) => ({ k: "화면", t: name, icon, a: `data-go="#${id}"` })));
  const run = [["명령 내리기 (CEO AI)", "bolt", 'data-open="cmd"'], ["클로드 코드처럼 만들기", "bolt", 'data-open="cmd"'],
    ["하루 자동 운영", "gear", 'data-cmd="daily" data-label="일일 자동운영"'], ["새 사업 찾기", "search", 'data-open="scout"'],
    ["수익 점검", "chart", 'data-cmd="biz review" data-label="ROI 리뷰"'], ["AI 팀 개선", "dna", 'data-cmd="agent upgrade" data-label="팀 업그레이드"'],
    ["매출 기록", "money", 'data-open="log"'], ["쌓인 일 처리", "inbox", 'data-cmd="jobs" data-label="작업큐 처리"'],
    ["사업 될지 전부 테스트", "pulse", 'data-cmd="test all" data-label="전체 생존 테스트"'], ["인기 영상 분석", "trend", 'data-cmd="benchmark" data-label="인기 영상 분석"'],
    ["블로그 글", "pen", 'data-cmd="blog" data-label="블로그 글"'], ["트렌드 수집", "news", 'data-cmd="news" data-label="정보 수집"'],
    ["AI 연결 점검", "cpu", 'data-cmd="ai check" data-label="연결 점검"'], ["AI 대결", "cpu", 'data-open="arena"'],
    ["새 팀 만들기", "team", 'data-open="newagent"'], ["자동 작업 만들기", "flow", 'data-open="newpipe"'], ["사이트 추가", "globe", 'data-open="addsite"'],
    ["올리기 대기열 새로고침", "upload", 'data-upbuild="1"'], ["음악 등록 방법", "music", 'data-open="music"'], ["크몽 판매 글", "cart", 'data-open="kmong"'],
    ["Agensi 판매 키트", "cart", 'data-open="agensi"'], ["스킬 찾기", "search", 'data-open="hubsearch"'], ["키 넣기", "key", 'data-open="keys"'],
    ["구글 연결", "link", 'data-open="google"'], ["설정", "gear", 'data-open="settings"'], ["데이터 새로고침", "refresh", 'data-reload="1"']]
    .map(([t, icon, a]) => ({ k: "명령", t, icon, a }));
  return go.concat(run);
}
let PAL = { q: "", i: 0 };
function openPalette() {
  $("#palette").hidden = false; PAL = { q: "", i: 0 }; $("#palQ").value = ""; paintPalette(); setTimeout(() => $("#palQ").focus(), 20);
}
function closePalette() { $("#palette").hidden = true; }
function paintPalette() {
  const q = PAL.q.trim().replace(/\s+/g, "").toLowerCase();
  const list = paletteItems().filter((x) => !q || (x.k + x.t).replace(/\s+/g, "").toLowerCase().includes(q));
  PAL.i = Math.max(0, Math.min(PAL.i, list.length - 1));
  $("#palList").innerHTML = list.length ? list.map((x, n) => `<button class="pal-it ${n === PAL.i ? "on" : ""}" ${x.a} data-pal="${n}">${I(x.icon)}<span class="grow">${esc(x.t)}</span><small>${x.k}</small></button>`).join("")
    : `<div class="pal-none">'${esc(PAL.q)}' 와 맞는 항목이 없어요 — Enter로 CEO AI에게 그대로 시키기</div>`;
}

/* ───────── 라우터 & 이벤트 ───────── */
function render() {
  if ((location.hash || "").startsWith("#flow=")) {  // 내 Flow 프로젝트 링크를 이 폰에만 저장(저장소에는 안 올라감)
    const u = decodeURIComponent(location.hash.slice(6));
    if (/^https:\/\/(flow\.google\.com|labs\.google)\//.test(u)) { store.set("flow_url", u); toast("내 Flow 프로젝트 연결됨 — 스토리 장면에서 바로 열려요"); }
    history.replaceState(null, "", "#story");
  }
  const hash = location.hash || "#home";
  const pg = pageOf(hash);
  paintChrome(pg);
  if (!D) { $("#view").innerHTML = `<div class="skeleton"></div><div class="skeleton"></div>`; return; }
  if (hash.startsWith("#report=")) return viewReport(decodeURIComponent(hash.slice(8)));
  const quick = { "#cmd": commandSheet, "#google": googleSheet, "#keys": keysSheet };  // 홈 화면 아이콘 바로가기
  if (quick[hash]) { history.replaceState(null, "", "#home"); paintChrome(PAGE.home); $("#view").innerHTML = `<div class="view-enter page-home">${viewHome()}</div>`; return openSheet(quick[hash]()); }
  const v = { channels: viewChannels, upload: viewUpload, more: viewMoreHub, home: viewHome, make: viewMake, story: viewStory, videos: viewVideos, sales: viewSales, pipes: viewPipes, pc: viewPc, services: viewServices,
    biz: viewBiz, team: viewTeam, ai: viewAI, reports: viewReports, handoff: viewHandoff }[pg.id] || viewHome;
  const stale = D.app_version && D.app_version > APP_V
    ? `<button class="card tap update-card" id="appUpdate"><b id="appUpdate2">새 버전이 있어요</b><span class="m" style="display:block" id="appUpdate3">눌러서 최신 화면 받기 (키 등록 상태·새 기능 반영)</span></button>` : "";
  const warning = REFRESH_ERRORS.length ? `<div class="card alert sync-alert"><b>일부 데이터 갱신 실패</b><p class="m">${esc(REFRESH_ERRORS.join(" · "))} · 마지막 정상 데이터를 유지하며 없는 데이터는 확인 불가로 표시합니다.</p><button class="btn small ghost" data-reload="1">다시 불러오기</button></div>` : "";
  $("#view").innerHTML = unemoji(`<div class="view-enter page-${pg.id}">${stale}${warning}${v()}</div>`);
}
const KMC = {};
async function kmongSheet(src = "kmong", head = "크몽 판매 글") {
  let KM;
  try { KM = KMC[src] = KMC[src] || await (await fetch(`${src}/listings.json?t=` + Date.now())).json(); } catch { return "<h3>판매 글을 불러오지 못했어요</h3>"; }
  const cp = (t, label) => `<button class="btn small ghost" data-copy="${esc(t)}">${label}</button>`;
  return `<h3>${head}</h3><ol class="steps-ol">${KM.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>
    ${KM.items.map((x) => `<div class="card km">${x.thumb ? `<img src="${esc(x.thumb)}" alt="썸네일 — 길게 눌러 저장" loading="lazy">` : ""}
      <div class="t wrap">${esc(x.title)}</div><div class="m">카테고리: ${esc(x.category)}</div>
      <div class="btns">${cp(x.title, "제목")}${cp(x.tags.join(", "), "검색어")}</div>
      ${x.packages.map((p) => `<div class="row" style="padding:6px 0"><span class="pill accent">${esc(p.name)}</span><div class="grow"><div class="t">${p.price.toLocaleString()}원 · ${esc(p.desc)}</div>
        <div class="m">작업 ${p.days}일 · 수정 ${p.revisions}회</div></div>${cp(String(p.price), "가격")}</div>`).join("")}
      <div class="note wrap">${esc(x.description).replace(/\n/g, "<br>")}</div>
      <div class="btns">${cp(x.description, "설명 전체")}${cp(x.faq.map((f) => "Q. " + f[0] + "\nA. " + f[1]).join("\n\n"), "FAQ")}</div>
      ${x.file ? `<a class="btn ghost small" style="margin-top:8px;display:block;text-align:center" href="${esc(x.file)}" target="_blank" rel="noopener" download>${x.file.endsWith(".zip") ? "올릴 zip 받기" : "판매할 PDF 받기"}</a>` : ""}</div>`).join("")}`;
}
const hubSheet = () => `<h3>통합 검색</h3><p class="sub" style="margin:0">이미 있는 스킬·프롬프트·에이전트부터 찾고, 없으면 skills.sh(설치 수 순)·깃허브·웹까지 찾아요</p>
  <div class="field"><input id="hubQ" maxlength="120" placeholder="예: 블로그 글 상위노출 / 영상 대본 훅 / 엑셀 자동화"></div>
  <button class="btn" id="hubBtn" style="width:100%">검색</button><p class="sub">1~2분 뒤 홈 맨 아래 '자세히 보기 → 최근 명령 결과'에서 볼 수 있어요</p>`;
const SHEETS = { cmd: commandSheet, storychan: storyChanSheet, hubsearch: hubSheet, kmong: () => "<h3>불러오는 중…</h3>", newchan: newChanSheet, music: musicSheet, newpipe: newPipeSheet, google: googleSheet, addsite: addSiteSheet, scout: scoutSheet, log: logSheet, newagent: newAgentSheet, arena: arenaSheet, keys: keysSheet, settings: settingsSheet };

document.addEventListener("click", (e) => {
  if (e.target.closest("[data-palclose]")) return closePalette();
  if (e.target.closest(".pal-it")) closePalette();  // 팔레트 항목: 닫고 아래 공통 처리(이동·실행·시트)로
  if (e.target.closest("[data-palette]")) return openPalette();
  if (e.target.closest("[data-reload]")) return load();
  const pin = e.target.closest("[data-pin]");
  if (pin) { PIN = pin.dataset.pin; const v = document.querySelector(`video[data-pvfile="${CSS.escape(PIN)}"]`); if (v) { v.pause(); v.controls = false; v.parentElement.classList.add("pinning"); }
    return toast("멈춘 화면에서 고칠 자리를 톡 눌러 주세요"); }
  const pv = e.target.closest("video[data-pvfile]");
  if (pv && PIN === pv.dataset.pvfile) {
    const r = pv.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height, t = pv.currentTime;
    const note = prompt(`${t.toFixed(1)}초 · 이 자리에서 무엇을 고칠까요? (예: 자막을 더 위로 / 목소리 더 느리게)`);
    pv.controls = true; pv.parentElement.classList.remove("pinning"); PIN = null;
    if (note && note.trim()) dispatch(`feedback add ${q(pv.dataset.pvfile)} ${t.toFixed(1)} ${x.toFixed(3)} ${y.toFixed(3)} ${q(note.trim().slice(0, 200))}`, "", "영상 피드백");
    return;
  }
  const upq = e.target.closest("[data-upq]");
  if (upq) { const openedId=upq.dataset.upq; openSheet(upSheet(openedId)); refreshSecrets().then(() => { const g=$("#upGo"); if (g && !$("#sheet").hidden && g.dataset.id===openedId && !g.disabled) { const title=$("#upTitle")?.value, picked=$("#upChSeg .accent")?.dataset.upch; $("#sheetBody").innerHTML=upSheet(openedId); if(title!==undefined && $("#upTitle"))$("#upTitle").value=title; if(picked)$("#upChSeg")?.querySelectorAll("button").forEach(b=>b.classList.toggle("accent",b.dataset.upch===picked)); paintBook(picked); } }); return; }
  const upch = e.target.closest("[data-upch]");
  if (upch) { upch.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("accent", b === upch));
    paintBook(upch.dataset.upch); return; }
  if (e.target.id === "upGo") return upGo(e.target.dataset.id);
  if (e.target.id === "upShare") return upShare(e.target.dataset.id);
  if (e.target.closest("[data-upbuild]")) return upBuild();
  if (e.target.closest("[data-uphelp]")) { e.preventDefault(); openSheet(upHelpSheet()); refreshSecrets().then(() => { if (!$("#sheet").hidden && /채널 연결하는 법/.test(($("#sheetBody h3") || {}).textContent || "")) $("#sheetBody").innerHTML = upHelpSheet(); }); return; }
  const sec = e.target.closest("[data-sec]");
  if (sec) { openSheet(secretSheet(sec.dataset.sec)); setTimeout(() => $("#secVal") && $("#secVal").focus(), 50); return; }
  if (e.target.id === "secBtn") return saveSecret(e.target.dataset.name);
  const pcb = e.target.closest("[data-pc]");
  if (pcb) return PC() ? pcRun("/api/pc", { action: pcb.dataset.pc }, pcb.dataset.label || "PC 작업")
    : dispatch(`pc ${pcb.dataset.pc}`, "", `PC로 보냄: ${pcb.dataset.label || "PC 작업"}`);
  if (e.target.id === "pcCmdBtn") {
    const c = ($("#pcCmd").value || "").trim(); if (!c) return toast("명령을 적어 주세요");
    return PC() ? pcRun("/api/run", { command: c }, c.slice(0, 30)) : dispatch(`pc cmd ${q(c)}`, "", `PC로 보냄: ${c.slice(0, 20)}`);
  }
  const lk = e.target.closest("[data-lk]");
  if (lk) { lk.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("accent", b === lk)); return; }
  const sv = e.target.closest("[data-svc]");
  if (sv) { sv.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("accent", b === sv)); return; }
  const gb = e.target.closest("[data-genre]");
  if (gb) { gb.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("accent", b === gb)); return; }
  const vid = e.target.closest("[data-video]");
  if (vid && D) { e.preventDefault(); return openSheet(videoSheet(vid.dataset.video)); }
  const el = e.target.closest("[data-go],[data-cmd],[data-open],[data-idea],[data-cmdlog],[data-errlog],[data-filter],[data-fill],[data-fill2],[data-copy],[data-prov],[data-close],[data-v]");
  if (!el) return;
  const ds = el.dataset;
  if (ds.close !== undefined) return closeSheet();
  if (ds.go) { closeSheet(); location.hash = ds.go; return; }
  if (ds.cmd) return dispatch(ds.cmd, "", ds.label);
  if (ds.open === "kmong" || ds.open === "agensi") { openSheet("<h3>불러오는 중…</h3>");
    (ds.open === "agensi" ? kmongSheet("agensi", "Agensi 스킬 판매 (해외 · 달러)") : kmongSheet()).then((h) => { $("#sheetBody").innerHTML = h; }); return; }
  if (ds.open === "hubsearch") return openSheet(hubSheet());
  if (ds.open === "keys") { openSheet(keysSheet()); refreshSecrets().then(() => { if (!$("#sheet").hidden && $("#sheetBody h3") && /키 넣기/.test($("#sheetBody h3").textContent)) $("#sheetBody").innerHTML = keysSheet(); }); return; }
  if (ds.open) { if (D && !D.empty) openSheet(SHEETS[ds.open](ds.id)); else if (ds.open === "settings") openSheet(settingsSheet()); return; }
  if (ds.idea) return openSheet(ideaSheet(ds.idea));
  if (ds.errlog !== undefined) { const r = D.errors[+ds.errlog];
    return openSheet(`<h3>${esc(r.msg)}</h3><p class="sub" style="margin:0">${ago(r.ts)} · ${esc(r.cmd || "")}</p>
      <div class="field"><label>원문</label><div class="card md"><pre><code>${esc(r.error)}</code></pre></div></div>`); }
  if (ds.cmdlog !== undefined) { const c = D.commands[+ds.cmdlog];
    return openSheet(`<h3>${esc(cmdName(c.cmd))}${c.ok ? "" : " · 실패"}</h3><p class="sub" style="margin:0">${ago(c.ts)} · ${esc(c.cmd)}</p>
      <div class="field"><div class="card md"><pre><code>${esc(c.output)}</code></pre></div></div>`); }
  if (ds.prov) return openSheet(provSheet(ds.prov));
  if (ds.filter) { bizFilter = ds.filter; return render(); }
  if (ds.fill) { $("#goal").value = ds.fill; return $("#goal").focus(); }
  if (ds.copy) { navigator.clipboard?.writeText(ds.copy).then(() => toast(`복사됨: ${ds.copy.slice(0, 40)}`), () => toast("복사 실패 — 길게 눌러 복사해 주세요")); return; }
  if (ds.fill2) { $("#pipeDesc").value = ds.fill2; return $("#pipeDesc").focus(); }
  if (ds.v) {
    el.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b === el));
    if (el.parentElement.id === "theme") { store.set("theme", ds.v === "auto" ? "" : ds.v); applyTheme(); }
  }
});
document.addEventListener("click", async (e) => {
  const id = e.target.id;
  if (id === "goBtn") { const g = $("#goal").value.trim(); if (!g) return toast("할 일을 입력해 주세요"); dispatch("daily", g, "목표"); }
  if (id === "codeBtn") { const g = $("#goal").value.trim(); if (!g) return toast("만들 것을 입력해 주세요");
    dispatch(`code ${q(g)}`, "", "클로드 코드식 작업"); }
  if (id === "arenaBtn") { const g = $("#arenaTask").value.trim(); if (!g) return toast("문제를 입력해 주세요");
    dispatch(`ai arena ${q(g)}`, "", "AI 대결"); }
  if (id === "logBtn") {
    const iid = $("#lid").value, amt = parseFloat($("#lamt").value), cur = $("#lcur").value;
    const type = $("#ltype .on").dataset.v, note = $("#lnote").value.trim().slice(0, 60);
    if (!iid || !(amt > 0)) return toast("사업과 금액을 확인해 주세요");
    dispatch(`biz log ${iid} --${type} ${amt} --currency ${cur}${note ? " --note " + q(note) : ""}`, "", "매출 기록");
  }
  if (id === "fmBtn" || id === "fmPc") { const t = $("#fmTopic").value.trim(); if (!t) return toast("주제를 적어 주세요");
    const a = $("#fmAsp .accent")?.dataset.lk || "16:9", lk = $("#fmLook .accent")?.dataset.lk || "studio";
    dispatch(id === "fmPc" ? `local plan film ${q(t)} --aspect ${a} --look ${lk}` : `film ${q(t)} --aspect ${a} --look ${lk}`, "",
      id === "fmPc" ? "다큐 대본 → PC 영상공장" : "시네마틱 다큐 제작"); }
  if (id === "lcBtn") { const br = $("#lcBrief").value.trim(); const k = $("#lcKind .accent")?.dataset.lk || "horror";
    dispatch(`local plan ${k} ${q(br || (k === "ainews" ? "이번 주 AI 소식" : "아파트 복도 공포"))}`, "", "PC 렌더 쇼츠 대본"); }
  if (id === "hubBtn") { const v = $("#hubQ").value.trim(); if (!v) return toast("찾을 내용을 적어 주세요"); dispatch(`search all ${q(v)}`, "", "통합 검색"); }
  if (id === "odBtn") {
    const r = $("#odReq").value.trim(); if (!r) return toast("고객 요청을 붙여넣어 주세요");
    const svc = $("#odSvc .accent")?.dataset.svc || "review";
    dispatch(`order ${svc} ${q(r.slice(0, 6000))}`, "", "주문 납품본 만들기");
  }
  if (id === "stNew") {
    const lg = $("#stLog").value.trim(); if (!lg) return toast("한 줄 줄거리를 적어 주세요");
    const g = $("#stGenre .accent")?.dataset.genre || "";
    dispatch(`story new ${q(lg)}${g ? " --genre " + q(g) : ""}`, "", "새 AI 스토리 + 1화");
  }
  if (id === "vTest" || id === "vMake") {
    const t = $("#vTopic").value.trim();
    dispatch(`shorts${id === "vTest" ? " --private" : ""}${t ? " --topic " + q(t) : ""}`, "", id === "vTest" ? "영상 테스트 제작" : "영상 제작");
  }
  if (id === "pipeBtn") {
    const d = $("#pipeDesc").value.trim(); if (!d) return toast("하고 싶은 자동화를 적어 주세요");
    dispatch(`pipeline new ${q(d)}`, "", "파이프라인 만들기");
  }
  if (id === "siteBtn") {
    const u = $("#siteUrl").value.trim();
    if (!/^https:\/\/[^\s"]+$/.test(u)) return toast("https:// 로 시작하는 주소를 넣어 주세요");
    dispatch(`news add ${q(u)}`, "", "사이트 추가");
  }
  if (id === "agentBtn") {
    const n = $("#aname").value.trim().toLowerCase().replace(/[^a-z0-9_]/g, "_"), d = $("#adesc").value.trim();
    if (!n || !d) return toast("이름과 하는 일을 입력해 주세요");
    dispatch(`agent new ${n} ${q(d)}`, "", "새 팀 만들기");
  }
  if (/^appUpdate/.test(id)) { toast("새 버전 받는 중…"); return forceUpdate(); }
  if (id === "tokSave") {
    const v = $("#tok").value.trim(); if (v) store.set("gh_token", v);
    if (!token()) return toast("토큰을 붙여넣어 주세요");
    // 실행 권한 확인: 없는 워크플로에 실행 요청 → 권한 있으면 404, 없으면 403 (실제 실행 안 됨)
    try { await gh(`/repos/${REPO}/actions/workflows/permission-probe.yml/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main" }) }); }
    catch (err) {
      const code = String(err.message).slice(0, 3);
      if (code === "404" || code === "422") { toast("연결 성공! 이제 앱에서 바로 실행돼요"); return closeSheet(); }
      return openSheet(tokenFixSheet(code));
    }
  }
  if (id === "tokDel") { store.set("gh_token", ""); toast("토큰을 삭제했어요"); closeSheet(); }
});
document.addEventListener("error", (e) => { const t = e.target; if (t.tagName !== "IMG" || !t.closest(".thumb")) return;
  if (t.dataset.fb) { t.src = t.dataset.fb; delete t.dataset.fb; } else t.remove(); }, true);
document.addEventListener("load", (e) => { const t = e.target;  // 유튜브의 '썸네일 없음' 회색 그림(120px)도 대체
  if (t.tagName === "IMG" && t.closest(".thumb") && t.naturalWidth <= 120) t.dispatchEvent(new Event("error")); }, true);
document.addEventListener("keydown", (e) => {
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "");
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); return $("#palette").hidden ? openPalette() : closePalette(); }
  if (!$("#palette").hidden) {
    if (e.key === "Escape") return closePalette();
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); PAL.i += e.key === "ArrowDown" ? 1 : -1; paintPalette();
      const on = $("#palList .on"); if (on) on.scrollIntoView({ block: "nearest" }); return; }
    if (e.key === "Enter") { e.preventDefault(); const on = $("#palList .on");
      if (on) return on.click();
      const g = PAL.q.trim(); closePalette(); if (g) { openSheet(commandSheet()); $("#goal").value = g; } return; }
    return;
  }
  if (e.key === "Escape") return closeSheet();
  if (!typing && $("#sheet").hidden && !e.ctrlKey && !e.metaKey && !e.altKey) {
    if (e.key === "/") { e.preventDefault(); return openPalette(); }
    const n = +e.key; if (n >= 1 && n <= GROUPS.length) { const g = GROUPS[n - 1]; location.hash = "#" + groupLanding(g); }
  }
});
document.addEventListener("change", (e) => {
  const id=e.target.id;
  if(id === "handoffFilter") handoffFilter=e.target.value;
  else if(id === "uploadFilter") uploadFilter=e.target.value;
  else if(id === "uploadChannel") uploadChannel=e.target.value;
  else return;
  render(); $("#"+id)?.focus({preventScroll:true});
});
document.addEventListener("input", (e) => { if (e.target.id === "palQ") { PAL.q = e.target.value; PAL.i = 0; paintPalette(); } });
$("#fab").onclick = () => openSheet(commandSheet());
$("#cmdTop").onclick = () => openSheet(commandSheet());
$("#searchBtn").onclick = () => openPalette();
$("#settingsBtn").onclick = () => openSheet(settingsSheet());
$("#refreshBtn").onclick = () => { load(); if(token()) pollRun(); };
window.addEventListener("hashchange", () => { closeSheet(); closePalette(); window.scrollTo(0, 0); $("#view").scrollTop = 0; render(); });

function applyTheme() {
  const t = store.get("theme");
  t ? document.documentElement.setAttribute("data-theme", t) : document.documentElement.removeAttribute("data-theme");
}
applyTheme();
setInterval(() => { const c = $("#clock"); if (c) c.textContent = new Date().toTimeString().slice(0, 5); paintStatus(); }, 15000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) load(true); });
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => {});
render();
load(true);
if (token()) pollRun();
