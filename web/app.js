"use strict";
const $ = (q) => document.querySelector(q),
  app = $("#app"),
  modal = $("#dialog");
const paths = {
  safe: "M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM7.5 12l3 3 6-6",
  alert: "M10.3 4a2 2 0 0 1 3.4 0l8 14a2 2 0 0 1-1.7 3H4a2 2 0 0 1-1.7-3ZM12 9v5m0 3h.01",
  cloud: "M7 18H5a4 4 0 0 1-.9-7.9A8 8 0 0 1 19.5 9a4.6 4.6 0 0 1-.5 9h-2m-5 3V10m-4 4 4-4 4 4",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  back: "M20 12H4m6-6-6 6 6 6",
  down: "m6 9 6 6 6-6",
  shield: "M12 2 3.7 5v6c0 5 4 9 8.3 11 4.3-2 8.3-6 8.3-11V5L12 2Zm-4 9 3 3 5-5",
  help: "M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 4.5 2.6c-1 .5-1.5 1-1.5 2.3M12 17h.01",
  clock: "M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM12 6v6l4 2",
  doc: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8ZM14 2v6h6M8 12h8M8 16h5",
  calc: "M6 2h12a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2Zm2 5h8v2H8zm0 6h.1m4 0h.1m4 0h.1M8 17h.1m4 0h.1m4 0h.1",
  check: "m4 12 5 5L20 6",
  close: "m6 6 12 12M18 6 6 18",
  edit: "M16 3l5 5L8 21H3v-5Zm-3 3 5 5",
  copy: "M8 8h13v13H8zM4 16H3V3h13v1",
  minus: "M5 12h14",
  lock: "M6 10h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2ZM8 10V7a4 4 0 0 1 8 0v3m-4 5v2",
  save: "M12 3v12m-5-5 5 5 5-5M3 15v6h18v-6",
  share: "M5 9h-2v12h18V9h-2M12 15V2m-5 5 5-5 5 5",
  info: "M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM12 11v6m0-10h.01",
  trash: "M3 6h18m-15 0 1 15h10l1-15m-9 0V3h6v3m-5 4v7m4-7v7",
};
const icon = (id) => `<svg aria-hidden="true" class="ico" viewBox="0 0 24 24"><path d="${paths[id]}"/></svg>`;
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const btn = (a, label, cl = "link", extra = "") =>
  `<button type="button" class="${cl}" data-act="${a}" ${extra}>${label}</button>`;
const cash = (x) => "¥" + (x / 100).toLocaleString("zh-CN", { maximumFractionDigits: 2 });
const art = (id) => `<svg class="art" aria-hidden="true" viewBox="0 0 120 120"><use href="#${id}"/></svg>`;
const names = {
  price: ["费用明细页", "学费总额、各项费用和优惠明细", "abacus"],
  terms: ["退费条款页", "扣费方式、不退费条件和申请期限", "files"],
  chat: ["销售聊天记录", "如“不过全退”的聊天截图或文字", "chat"],
  proof: ["付款凭证", "显示实付金额的记录，未付款可跳过", "invoice"],
};
const keys = Object.keys(names),
  blank = () => Object.fromEntries(keys.map((k) => [k, ""]));
const example = window.staticExample?.input ?? {
  price: "考研全程协议班\n课程总价：12,800 元，含课程与配套资料。",
  terms:
    "考试未通过，扣除资料费 1,200 元、服务费 2,800 元后退还余额。\n出勤率低于 85%，不予退费。\n考试成绩公布后 15 日内提交申请，逾期不予退费。\n审核通过后 30 个工作日内退款。",
  chat: "同学放心，考研不过全退，一分不少。",
  proof: "支付成功\n实付金额：¥12,800.00",
};
const bye = "谢谢老师，我想先仔细看一下合同和退费条款，考虑清楚后再联系您。";
const isPages = Boolean(window.RefundPages);
let state = { stage: 0, docs: blank(), notes: blank(), report: null, demo: false, manual: {} },
  serial = 0,
  timer,
  pending = false;
const count = () => keys.filter((k) => state.docs[k].trim()).length;
function notify(s) {
  const el = $("#toast");
  el.textContent = s;
  el.classList.add("show");
  clearTimeout(timer);
  timer = setTimeout(() => el.classList.remove("show"), 3200);
}
function openDialog(title, html) {
  modal.innerHTML =
    `<div class="row"><h2 id="modalTitle">${title}</h2>${btn("close", icon("close"), "close", 'aria-label="关闭"')}</div>` +
    html;
  if (!modal.open) {
    // Reserve only the space occupied by a real scrollbar, not by overlay scrollbars.
    const gutter = window.innerWidth - document.documentElement.clientWidth;
    document.body.style.setProperty("--scrollbar-width", `${gutter}px`);
    modal.showModal();
  }
  modal.scrollTop = 0;
}
function reset(stage = 0) {
  serial++;
  pending = false;
  state = { stage, docs: blank(), notes: blank(), report: null, demo: false, manual: {} };
  modal.close();
  render();
}
function titleCopy() {
  return state.demo ? "示例报告 · 虚构数据" : "仅供自查，非法律意见";
}
function move(stage) {
  if (pending) return;
  state.stage = stage;
  render();
}
function home() {
  const steps = [
    ["files", "上传合同材料", "拍下费用页和退费条款，<br>也可以直接粘贴原文。"],
    ["abacus", "查看退费试算", "看看预计能退多少钱，<br>哪些情况可能不退费。"],
    ["chat", "生成提问清单", "签约前问清三个问题，<br>请课程顾问书面答复。"],
  ];
  return `<section class="hero" aria-labelledby="hero-title">
    <div class="hero-body">
      <span class="over">${icon("clock")}约 3 分钟<span></span>签约前自查</span>
      <h1 id="hero-title">考研保过班，<br>没考上<span>能退多少<svg viewBox="0 0 250 21" aria-hidden="true" preserveAspectRatio="none"><path fill="#ffca32" d="M3 15C41 4 175-4 241 7Q252 9 246 13C179 9 68 11 7 20Q0 21 3 15Z"/></svg>？</span></h1>
      <p class="lede">根据合同试算可退金额，核对扣费和不退条件。<br>签约前，用提问清单向课程顾问逐项确认。</p>
      <div class="actions">${btn("start", "开始自查" + icon("arrow"), "btn primary")}${btn("example", icon("doc") + "查看示例报告", "btn secondary")}</div>
      <div class="trust"><span>${icon("safe")}免费使用</span><i></i><span>${icon("safe")}无需注册</span><i></i><span>${icon("lock")}${isPages ? "浏览器内处理" : "材料仅在本机处理"}</span></div>
    </div>
    <img class="hero-art" src="./hero.svg" width="700" height="550" alt="放大镜聚焦培训合同中标黄的退费条款，旁边是盾牌和金币">
  </section>
  <section class="process" aria-labelledby="steps-title">
    <h2 id="steps-title">三步看清退费条件</h2>
    <ol class="steps3">${steps.map(([i, h, t], n) => `<li class="mini">${art(i)}<div><span class="number">STEP 0${n + 1}</span><h3>${h}</h3><p>${t}</p></div></li>`).join("")}</ol>
  </section>`;
}
function progress() {
  const labels = ["上传材料", "自查报告", "提问清单"];
  return `<nav class="progress" aria-label="自查进度">${labels
    .map((t, i) => {
      if (i + 1 < state.stage) return btn(i ? "result" : "start", `<b>${icon("check")}</b>${t}`, "step done");
      const current = i + 1 === state.stage;
      return `<div class="step${current ? " now" : ""}" ${current ? 'aria-current="step"' : ""}><b>${i + 1}</b>${t}</div>`;
    })
    .join('<span class="rule"></span>')}</nav>`;
}
const demoBar = () =>
  state.demo
    ? `<div class="demo-bar row"><span><b>示例模式</b>虚构合同，仅供体验。</span>${btn("fresh", "用我的材料 →", "link")}</div>`
    : "";
function heading(title, sub, action = "") {
  return `<div class="heading"><div class="row"><h1 class="title">${title}</h1>${action}</div><p class="sub">${sub}</p></div>`;
}
function slot(k, n) {
  const [name, tip, i] = names[k],
    ok = state.docs[k].trim();
  const label = ok ? icon("check") + "已提供" : n === 3 ? "选填" : n === 1 ? "优先提供" : "";
  return `<article class="slot${ok ? " filled" : ""}" data-slot="${k}">
    <div class="card-title"><div class="lab">${art(i)}<div><h3>${name}</h3><p class="sub">${tip}</p></div></div>
    ${label ? `<span class="tag ${ok ? "complete" : n === 1 ? "amber" : ""}">${label}</span>` : ""}</div>
    ${ok ? btn("edit:" + k, esc(state.docs[k]), "preview", `aria-label="核对${name}"`) : btn("pick:" + k, icon("cloud") + "拍照或选择文件", "drop", `aria-label="上传${name}"`)}
 <div class="file-actions">${ok ? `<span>${esc(state.notes[k] || "已填入文字")}</span><div class="tools">${btn("pick:" + k, "添加")}${btn("edit:" + k, "核对 / 修改")}${btn("remove:" + k, "移除", "link danger")}</div>` : `<span>图片 / PDF · ≤ 16 MB</span>${btn("edit:" + k, icon("edit") + "粘贴文字", "link", `aria-label="粘贴${name}文字"`)}`}</div>
 <input hidden type="file" id="file-${k}" multiple accept="image/png,image/jpeg,image/webp,image/bmp,application/pdf,.pdf" aria-label="选择${name}" /></article>`;
}
function missing() {
  if (!count()) return "还没拿到合同？可以先载入示例，或直接生成自查报告，查看需要向课程顾问索取的材料。";
  if (!state.docs.terms)
    return "尚未单独提供退费条款。如果费用页已包含完整条款，无需重复上传；否则建议向课程顾问索取。";
  if (!state.docs.price && !state.docs.proof)
    return "请确认退费条款中是否写明总价。若未写明，可补充费用页或付款凭证，也可在报告中手动填写金额。";
  return "请核对识别出的数字、百分号和“不退”条件。付款凭证可选，未付款可按总价试算。";
}
function upload() {
  return `${heading("上传合同材料", "可上传图片、PDF 或粘贴原文。请先遮挡姓名、证件号和账号。", !count() ? btn("fill", icon("doc") + "载入示例", "link quick") : btn("clear", icon("trash") + "清空材料", "link quick"))}${demoBar()}<div class="slots">${keys.map(slot).join("")}</div><div class="hint">${icon("info")}<span>${missing()}</span></div><div class="float-actions upload-actions"><div class="sub"><b>已提供 ${count()} / 4 项</b>　${isPages ? "浏览器内识别，不上传文件" : "本机识别，不保存原件"} · 每份 PDF 最多 ${isPages ? 12 : 32} 页</div>${btn("analyze", "生成自查报告" + icon("arrow"), "btn primary")}</div>`;
}
function moneyTitle(r) {
  if (r.worst != null) return cash(r.worst);
  if (r.amount != null) return "¥0 – " + cash(r.amount);
  return "金额待确认";
}
function source(l) {
  const [name, plain, url] = state.report.laws[l];
  return `<span class="law"><a href="${esc(url)}" rel="noopener noreferrer" target="_blank">${esc(name)} ↗</a>　${esc(plain)}</span>`;
}
function riskHtml(r, n) {
  return `<details class="card risk"><summary><span class="tag ${r.level}">${r.level === "red" ? "重点核对" : "建议问清"}</span>${esc(r.title)}${icon("down")}</summary><div class="risk-content"><b>材料摘录</b><div><div class="quote">${esc(r.quote)}</div><span class="note">${esc(r.source)} · 已整理空格和标点</span></div><b>通俗解释</b><div>${esc(r.plain)}</div><b>法规参考</b><div>${source(r.law)}</div><b>建议提问</b><div class="ask"><span>${esc(r.ask)}</span>${btn("riskcopy:" + n, icon("copy") + "复制", "copy")}</div></div></details>`;
}
function estimate(r) {
  const blocked = r.blocks.length > 0;
  const unknown = r.worst == null;
  const comparison = blocked && r.eligible != null;
  const noBlockNote = r.supplied.some((k) => k === "price" || k === "terms")
    ? "未发现明确规定整笔费用不予退还的条款，不代表一定能退费。"
    : "尚未提供合同条款，无法核对哪些情况不退费。";
  const label = blocked ? "触发不退条件时" : unknown ? "退费金额试算" : "满足已识别条件时，预计能退";
  const pair = comparison && cash(r.eligible).length <= 8;
  return `<div class="amount-title"><h3>${icon("calc")}退费试算</h3><span class="tag ${r.manual ? "amber" : ""}">${r.manual ? "手动试算" : r.eligible == null ? "待核对" : "按条款试算"}</span></div>
    <div class="scenarios${pair ? " paired" : ""}">
      <div class="scenario${blocked ? " blocked" : ""}"><span>${label}</span><div class="money ${unknown ? "unknown" : ""}">${moneyTitle(r)}</div></div>
      ${comparison ? `<div class="scenario"><span>满足退费条件时</span><strong class="eligible">${cash(r.eligible)}</strong></div>` : ""}
    </div>
    ${unknown && r.amount != null ? '<p class="note">缺少可用的计算依据。这里只列出零元到已知金额的范围，不代表实际能退多少。</p>' : ""}
    ${blocked ? `<p class="sumline">${icon("alert")}以下情况可能导致无法退费</p><ul>${r.blocks.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>` : `<p class="note">${noBlockNote}</p>`}
    ${
      r.eligible != null
        ? `<div class="formula"><span>${esc(r.basis)} · 退费公式</span>${r.formula
            .split(" − ")
            .map((part, i) => `<span class="term">${i ? "− " : ""}${esc(part)}</span>`)
            .join(" ")} <b class="term">= ${cash(r.eligible)}</b></div>`
        : ""
    }
    ${r.issues.map((s) => `<p class="note danger">• ${esc(s)}</p>`).join("")}${r.warnings.map((s) => `<p class="note">${esc(s)}</p>`).join("")}
    <div class="edit-actions">${btn("adjust", icon("edit") + "核对金额与试算公式")}${r.manual ? btn("unadjust", "恢复自动识别", "link muted") : ""}</div>`;
}
function report() {
  const r = state.report;
  return `${heading("退费自查报告", "以下金额按现有材料试算，不保证实际到账，也不判断条款是否有效。", btn("start", icon("back") + "补充材料", "link back"))}${demoBar()}<div class="review"><article class="card summary">${estimate(r)}</article>
 <aside class="stack"><div class="card"><div class="card-title"><h3>已提供 ${count()} / 4 项材料</h3><span class="tag ${r.confidence === "高" ? "" : "amber"}">完整度：${r.confidence}</span></div><div class="bar ${r.confidence === "低" ? "low" : ""}"><i style="width:${count() * 25}%"></i></div><div class="note">仅反映材料和公式是否齐备，不代表退款成功率。</div><div class="miss">${keys.map((k) => `<div class="${r.supplied.includes(k) ? "ready" : ""}">${icon(r.supplied.includes(k) ? "check" : "minus")}${names[k][0]}${r.supplied.includes(k) ? "" : k === "proof" ? " · 选填" : " · 待补"}</div>`).join("")}</div></div><div class="card next-card">${art("chat")}<h3>签约前怎么问？</h3><p class="note">三个问题，附对话示例。</p>${btn("cheat", "查看提问清单" + icon("arrow"), "btn primary wide")}${btn("print", icon("save") + "打印 / 保存报告 PDF")}</div></aside></div>
 <div class="row risk-head"><h2>风险清单 <span>${r.risks.length}</span></h2>${r.risks.length ? btn("toggle", "展开全部") : ""}</div><div class="risk-list">${r.risks.map(riskHtml).join("") || `<div class="card"><h3>${count() ? "暂未发现匹配的风险条款" : "还没有可核对的合同"}</h3><p class="sub">${count() ? "这不代表合同没有风险。" : "请向课程顾问索取费用明细和退费条款。"} 请确认缺勤、退班、未录取的处理方式和到账日期。</p></div>`}</div>
 <div class="float-actions tail">${btn("start", icon("back") + "返回材料")}${btn("cheat", "下一步：提问清单" + icon("arrow"), "btn primary")}</div>`;
}
function cheat() {
  const r = state.report;
  return `<section class="paper">${heading("签约前提问清单", "请课程顾问书面答复这三个问题。下方对话仅为示例。", btn("result", icon("back") + "返回报告", "link back"))}${demoBar()}${r.questions.map((q, n) => `<article class="card question"><div class="lab"><span class="qnum">0${n + 1}</span><div class="ask"><span>${esc(q.ask)}</span>${btn("qcopy:" + n, icon("copy") + "复制", "copy", `aria-label="复制第${n + 1}个问题"`)}</div></div><div class="talk"><div><span>顾问可能会说</span><p>${esc(q.sales)}</p></div><div><span>你可以这样说</span><p>${esc(q.reply)}</p></div></div><small class="law">参考：${esc(r.laws[q.law][0])}</small></article>`).join("")}
 <article class="card exit"><div class="row"><h3>暂不签约时，可以这样说</h3>${btn("bye", icon("copy") + "复制", "copy")}</div><p class="ask">${bye}</p></article><div class="actions">${btn("all", icon("copy") + "复制全部问题", "btn primary")}${btn("image", icon("save") + "保存长图", "btn secondary")}${btn("family", icon("share") + "分享给亲友", "btn secondary")}</div><p class="note center pad">长图含试算金额、提问和对话示例，不含原始文件。转发前请核对内容。</p></section>`;
}
function render(scroll = true, changedSlot = null) {
  // Animate navigation only. Editing one document must not replay the whole page.
  const previous = app.firstElementChild ? Number(document.body.dataset.stage) : -1;
  app.dataset.enter = state.stage === previous ? "" : state.stage > previous ? "forward" : "back";
  clearTimeout(timer);
  $("#toast").classList.remove("show");
  document.body.dataset.stage = String(state.stage);
  $("#nav-actions").innerHTML =
    btn(
      "privacy",
      icon("shield") + "<span>" + (isPages ? "浏览器内处理" : "隐私保护") + "</span>",
      "link shield",
      'aria-label="隐私保护"',
    ) +
    '<i class="divider"></i>' +
    btn("help", icon("help") + "使用帮助", "link") +
    (count() ? btn("clear", icon("trash") + "清空", "link") : "");
  app.innerHTML = state.stage
    ? `<div class="inner">${progress()}${[home, upload, report, cheat][state.stage]()}</div>`
    : home();
  if (changedSlot) {
    const card = app.querySelector(`[data-slot="${changedSlot}"]`);
    card.classList.add("changed");
    card.querySelector(".preview, .drop").focus({ preventScroll: true });
  }
  if (scroll) {
    window.scrollTo(0, 0);
    app.focus({ preventScroll: true });
  }
}
async function api(action, data) {
  if (isPages) return window.RefundPages(action, data);
  const res = await fetch("./" + action, {
    method: "POST",
    headers: {
      "X-RefundLens": "local",
      "Content-Type": action === "analyze" ? "application/json" : "application/octet-stream",
    },
    body: action === "analyze" ? JSON.stringify(data) : data,
  });
  const result = await res.json();
  if (!res.ok) throw new Error(result.error || "处理未完成，请稍后重试");
  return result;
}
function busy(text) {
  pending = true;
  const id = ++serial;
  openDialog(
    text,
    `<div class="hint"><span class="spin"></span><span>材料只在本机处理。${isPages ? "首次使用需加载识别组件，请稍候。" : "多页扫描件会需要一些时间。"}</span></div>${btn("close", "取消等待", "link")}`,
  );
  return id;
}
function stop() {
  serial++;
  pending = false;
  modal.close();
}
function fail(err) {
  pending = false;
  openDialog(
    "这次未能完成",
    `<p>${esc(err.message || "请检查网络或本机服务。")}</p><div class="actions">${btn("close", "知道了", "btn secondary")}</div>`,
  );
}
async function run() {
  const id = busy("正在核对条款和金额");
  try {
    const r = await api("analyze", { ...state.docs, manual: state.manual });
    if (id !== serial) return;
    state.report = r;
    stop();
    move(2);
  } catch (e) {
    if (id === serial) fail(e);
  }
}
function fill() {
  state.demo = true;
  state.manual = {};
  state.docs = { ...example };
  state.notes = blank();
  state.report = null;
}
function edit(k, extra = "", note = "") {
  const old = state.docs[k],
    value = [old, extra].filter(Boolean).join("\n");
  openDialog(
    (extra ? "核对识别结果 · " : "填写 / 核对 · ") + names[k][0],
    `<p>${extra ? esc(note) + "。请核对金额、否定词和百分号，修正后再保存。" : "直接粘贴原文，或手动修正已识别的内容。"}${old && extra ? " 本次识别内容已追加到原文末尾。" : ""}</p><label for="editor">${names[k][1]}</label><textarea id="editor" rows="8" maxlength="60000" placeholder="${esc(example[k])}"></textarea><div class="note" id="editor-note">仅当前页面保留 · 最多 6 万字</div><div class="actions">${btn("close", "取消", "btn secondary")}${btn("save:" + k, "确认保存", "btn primary")}</div>`,
  );
  $("#editor").value = value;
  $("#editor").dataset.note = note || state.notes[k] || "手动填写";
  $("#editor").focus();
}
async function readFiles(k, files) {
  if (!files.length || pending) return;
  if (files.length > 6) {
    notify("每次最多添加 6 份文件");
    return;
  }
  if (files.some((f) => f.size > 16 * 1024 * 1024 || !f.size)) {
    notify("文件为空或超过 16 MB，请重新选择");
    return;
  }
  const id = busy("正在识别材料");
  try {
    let chunks = [],
      notes = [];
    for (const f of files) {
      $("#modalTitle").textContent = `正在识别材料 ${chunks.length + 1} / ${files.length}`;
      const out = await api("recognize", f);
      if (id !== serial) return;
      chunks.push(out.text);
      notes.push(out.note);
    }
    pending = false;
    edit(k, chunks.join("\n"), notes.join("；"));
  } catch (e) {
    if (id === serial) fail(e);
  }
}
function adjust() {
  const m = state.manual,
    r = state.report;
  openDialog(
    "核对金额与试算公式",
    `<p>请根据书面条款填写。手动调整只影响试算金额，原合同中的不退费条件仍会显示。</p><form id="adjust-form"><label for="base">实付或预计支付金额（元）</label><input id="base" type="number" inputmode="decimal" min="0.01" max="100000000" step="0.01" required value="${esc(m.base ?? (r.amount != null ? r.amount / 100 : ""))}" placeholder="请填实际金额"><label for="mode">计算方式</label><select id="mode"><option value="auto">沿用识别的退费公式</option><option value="fee" ${m.fee != null ? "selected" : ""}>实付金额 − 确认扣费总额</option><option value="pct" ${m.pct != null ? "selected" : ""}>实付金额 × 退还比例</option></select><div id="extra-field" hidden><label for="extra"></label><input id="extra" type="number" step="0.01" min="0" inputmode="decimal" value="${esc(m.fee ?? m.pct ?? "")}"></div><div class="actions">${btn("close", "取消", "btn secondary")}<button class="btn primary" type="submit">重新试算</button></div></form>`,
  );
  const sync = () => {
    const m = $("#mode").value;
    $("#extra-field").hidden = m === "auto";
    $("#extra").required = m !== "auto";
    $("#extra").disabled = m === "auto";
    $("#extra").max = m === "pct" ? 100 : 100000000;
    $("#extra-field label").textContent =
      m === "pct" ? "退还比例（0–100%，不是扣费比例）" : "全部扣款合计（元）";
  };
  sync();
  $("#mode").onchange = () => {
    $("#extra").value = "";
    sync();
  };
  $("#adjust-form").onsubmit = (e) => {
    e.preventDefault();
    const m = $("#mode").value;
    state.manual = { base: $("#base").value };
    if (m !== "auto") state.manual[m] = $("#extra").value;
    run();
  };
}
async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    notify("已复制到剪贴板");
  } catch {
    openDialog("长按或选中复制", '<textarea id="manual-copy" readonly rows="8"></textarea>');
    $("#manual-copy").value = text;
    $("#manual-copy").select();
  }
}
function shortReport() {
  let r = state.report;
  return (
    (state.demo ? "【虚构示例】" : "") +
    (r.blocks.length ? "触发不退条件时：" : r.worst != null ? "满足已识别条件时：" : "金额待核对：") +
    moneyTitle(r) +
    (r.blocks.length && r.eligible != null ? "；符合退费条件时：" + cash(r.eligible) : "") +
    (r.manual ? "（手动试算）" : "")
  );
}
function familyText() {
  return `我在看一份考研保过班合同，能帮我一起核对一下吗？\n${shortReport()}\n${
    state.report.risks.length
      ? "想核对的条款：" +
        state.report.risks
          .slice(0, 5)
          .map((x) => x.title)
          .join("、") +
        "。"
      : "请帮忙看退费条件、扣款和期限。"
  }\n${state.report.questions.map((q, i) => `${i + 1}. ${q.ask}`).join("\n")}\n仅为签约前试算，不是法律意见。`;
}
function image() {
  const canvas = document.createElement("canvas"),
    c = canvas.getContext("2d");
  canvas.width = 1080;
  const lines = [],
    panels = [];
  const ink = "#152e59",
    blue = "#215bde",
    muted = "#516583";
  let y = 68;
  // Measure in advance: do not split amounts, or leave a punctuation mark on a line of its own.
  function add(text, size, color, weight = 500, space = 20, x = 92) {
    const font = `${weight} ${size}px "PingFang SC","Microsoft YaHei",sans-serif`;
    c.font = font;
    const chunks = text.match(/(?:[¥￥]?\d[\d,.]*%?|.)[，。？！：；、）]*/gu) || [];
    const available = 1080 - 2 * x;
    const length = chunks.reduce((sum, part) => sum + c.measureText(part).width, 0);
    const rows = Math.max(1, Math.ceil(length / available));
    const width = Math.min(available, length / rows + size * 1.5);
    let line = "";
    function flush() {
      lines.push({ text: line, font, color, x, top: y + size });
      y += size * 1.5;
      line = "";
    }
    for (const part of chunks) {
      if (line && c.measureText(line + part).width > width) flush();
      line += part;
    }
    if (line) flush();
    y += space;
  }
  add("退费算得清   /   对话示例", 29, blue, 700, 12);
  add("签约前提问清单", 60, ink, 750, 14);
  add(titleCopy() + " · " + new Date().toLocaleDateString("zh-CN"), 26, muted, 500, 31);
  const summaryTop = y;
  y += 24;
  for (const row of shortReport().split("；")) add(row, 34, ink, 700, 3);
  y += 18;
  panels.push([summaryTop, y - summaryTop, "#e3edff"]);
  y += 28;
  state.report.questions.forEach((q, i) => {
    const start = y;
    y += 30;
    add("0" + (i + 1) + "  /  " + q.ask, 38, ink, 700, 21);
    add("顾问可能会说：" + q.sales, 30, muted, 500, 10);
    add("你可以这样说：" + q.reply, 32, blue, 600, 16);
    add("参考：" + state.report.laws[q.law][0], 25, muted, 400, 27);
    panels.push([start, y - start, "#ffffff"]);
    y += 24;
  });
  y += 13;
  add("暂不签约时，可以这样说", 36, blue, 700, 9);
  add(bye, 34, ink, 600, 35);
  add("仅供签约前自查，不构成法律意见。请另存合同和凭证原件。", 25, muted, 400, 0);
  canvas.height = Math.ceil(y + 65);
  const fill = c.createLinearGradient(0, 0, 0, canvas.height);
  fill.addColorStop(0, "#fcfdff");
  fill.addColorStop(1, "#e8f1ff");
  c.fillStyle = fill;
  c.fillRect(0, 0, 1080, canvas.height);
  c.fillStyle = blue;
  c.fillRect(0, 0, 1080, 14);
  for (const [top, height, color] of panels) {
    c.fillStyle = color;
    c.beginPath();
    if (c.roundRect) c.roundRect(54, top, 972, height, 28);
    else c.rect(54, top, 972, height);
    c.fill();
    c.strokeStyle = "#d5e3ff";
    c.lineWidth = 2;
    c.stroke();
  }
  for (const { text, font, color, x, top } of lines) {
    c.font = font;
    c.fillStyle = color;
    c.fillText(text, x, top);
  }
  canvas.toBlob((b) => {
    if (!b) return notify("长图生成失败，请尝试截图");
    const url = URL.createObjectURL(b),
      a = document.createElement("a");
    a.href = url;
    a.download = "退费算得清-签约前提问清单.png";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    notify("已生成 PNG 长图，请查看浏览器下载");
  });
}
function help() {
  openDialog(
    "使用帮助",
    `<h3>1　上传合同材料</h3><p>优先提供费用明细和退费条款，可直接粘贴原文。完整合同 PDF 可放在「退费条款页」。如有聊天记录或付款凭证，也可以一并提供。</p><h3>2　核对退费试算</h3><p>请先核对识别出的金额、百分比和“不退”等关键词。系统支持全额退款、固定金额、单一比例和常见固定扣费。若按课时或分段计算，请先向机构核实，再手动试算。</p><p>展开风险清单，可查看材料摘录、通俗解释、法规参考和建议提问。若链接打开国家法律法规数据库，请搜索《消费者权益保护法》并查看第 26 条。</p><h3>3　用提问清单核实条款</h3><p>复制问题发给课程顾问，请对方书面答复并保留记录。清单中的对话是模拟示例，并非顾问的实际答复。你也可以保存长图或分享摘要。</p><div class="hint">仅用于中国大陆考研培训签约前自查，不提供条款效力认定。重要决定请结合完整合同及专业意见。</div>${btn("close", "明白了", "btn primary wide")}`,
  );
}
function privacy() {
  openDialog(
    "你的材料留在本机",
    `<p>${isPages ? "网页仅加载本站程序和识别模型。图片、PDF、文字解析与金额计算均在当前浏览器中进行，不会把材料发给网站服务器。" : "识别与计算由这台电脑上的 Python 程序完成。材料只传给本机服务，不调用外部模型，不保存上传原件。"}</p><p>无需注册，不收集手机号。原始材料请自己备份。点“清空”或刷新页面可清除当前记录；已下载的图片、PDF 和剪贴板内容需自行管理。</p><p>建议先遮挡身份证、银行卡号和联系方式。打开法条链接会前往外部公开网站，不会附带合同正文。</p><div class="actions">${btn("close", "知道了", "btn primary")}</div>`,
  );
}
function confirmClear() {
  openDialog(
    "清空本次自查记录？",
    `<p>本次填写的文字、试算结果和提问清单将从当前页面移除。已经下载的文件不会被删除。</p><div class="actions">${btn("close", "取消", "btn secondary")}${btn("confirmed", "确认清空", "btn primary")}</div>`,
  );
}
// Keep native summary keyboard behavior and the group action in sync.
function syncRiskToggle() {
  const button = app.querySelector('[data-act="toggle"]');
  if (button) button.textContent = app.querySelector(".risk:not([open])") ? "展开全部" : "收起全部";
}
app.addEventListener(
  "toggle",
  (e) => {
    if (e.target.matches(".risk")) syncRiskToggle();
  },
  true,
);

// Also cover Ctrl+P. Restore exactly the previously collapsed rows after printing.
let collapsedForPrint;
window.addEventListener("beforeprint", () => {
  collapsedForPrint ??= [...app.querySelectorAll(".risk:not([open])")];
  collapsedForPrint.forEach((d) => (d.open = true));
});
window.addEventListener("afterprint", () => {
  collapsedForPrint?.forEach((d) => (d.open = false));
  collapsedForPrint = null;
});

document.addEventListener("click", (e) => {
  const target = e.target.closest("[data-act]");
  if (!target) return;
  const [a, k] = target.dataset.act.split(":");
  if (pending && a !== "close") return;
  switch (a) {
    case "close":
      stop();
      break;
    case "home":
      move(0);
      break;
    case "start":
      move(1);
      break;
    case "result":
      move(2);
      break;
    case "cheat":
      move(3);
      break;
    case "fresh":
      reset(1);
      break;
    case "clear":
      confirmClear();
      break;
    case "confirmed":
      reset();
      break;
    case "example":
      if (count() && !state.demo) {
        openDialog(
          "打开虚构示例？",
          `<p>当前材料会被示例替换，请先保存需要的结果。</p><div class="actions">${btn("close", "取消", "btn secondary")}${btn("replace", "确认替换", "btn primary")}</div>`,
        );
        break;
      }
      fill();
      run();
      break;
    case "replace":
      fill();
      run();
      break;
    case "fill":
      fill();
      render();
      break;
    case "edit":
      edit(k);
      break;
    case "remove":
      state.docs[k] = "";
      state.notes[k] = "";
      state.manual = {};
      state.report = null;
      if (!count()) state.demo = false;
      render(false, k);
      break;
    case "save": {
      const el = $("#editor");
      if (el.value.length > 60000) {
        $("#editor-note").textContent = "超过 6 万字，请精简后保存。";
        return;
      }
      state.docs[k] = el.value.trim();
      state.notes[k] = el.dataset.note;
      state.manual = {};
      state.report = null;
      stop();
      render(false, k);
      break;
    }
    case "pick":
      $("#file-" + k).click();
      break;
    case "analyze":
      run();
      break;
    case "adjust":
      adjust();
      break;
    case "unadjust":
      state.manual = {};
      run();
      break;
    case "toggle": {
      const open = Boolean(app.querySelector(".risk:not([open])"));
      app.querySelectorAll(".risk").forEach((d) => (d.open = open));
      syncRiskToggle();
      break;
    }
    case "print": {
      window.print();
      break;
    }
    case "qcopy":
      copy(state.report.questions[k].ask);
      break;
    case "riskcopy":
      copy(state.report.risks[k].ask);
      break;
    case "all":
      copy(
        "老师您好，签约前想请您书面答复以下三个问题：\n" +
          state.report.questions.map((q, i) => `${i + 1}. ${q.ask}`).join("\n"),
      );
      break;
    case "bye":
      copy(bye);
      break;
    case "family":
      openDialog(
        "分享给亲友",
        `<p>以下摘要不含合同原文，请先核对再转发。</p><textarea rows="9" id="family"></textarea><div class="actions">${btn("familycopy", icon("copy") + "复制摘要", "btn secondary")}${navigator.share ? btn("share", icon("share") + "系统分享", "btn primary") : ""}</div>`,
      );
      $("#family").value = familyText();
      break;
    case "familycopy": {
      const text = $("#family").value;
      stop();
      copy(text);
      break;
    }
    case "share":
      navigator.share({ title: "帮我看看退费条件", text: $("#family").value }).catch(() => {});
      break;
    case "image":
      image();
      break;
    case "help":
      help();
      break;
    case "privacy":
      privacy();
      break;
  }
});
document.addEventListener("change", (e) => {
  if (e.target.type === "file") {
    const files = Array.from(e.target.files);
    e.target.value = "";
    readFiles(e.target.id.slice(5), files);
  }
});
for (const type of ["dragover", "dragleave", "drop"])
  document.addEventListener(type, (e) => {
    e.preventDefault();
    const el = e.target.closest("[data-slot]");
    if (!el || modal.open) return;
    el.classList.toggle("drag", type === "dragover");
    if (type === "drop") readFiles(el.dataset.slot, Array.from(e.dataTransfer.files));
  });
modal.addEventListener("cancel", (e) => {
  e.preventDefault();
  stop();
});
modal.addEventListener("click", (e) => {
  if (e.target === modal) {
    const box = modal.getBoundingClientRect();
    if (e.clientX < box.left || e.clientX > box.right || e.clientY < box.top || e.clientY > box.bottom)
      stop();
  }
});
render();
