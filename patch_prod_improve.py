# -*- coding: utf-8 -*-
import io, sys

fn = "index.html"
s = io.open(fn, encoding="utf-8", newline="").read()

def rep(old, new, cnt=1):
    global s
    n = s.count(old)
    if n != cnt:
        print("!! совпадений %d (ждали %d) у:\n%s" % (n, cnt, old[:200].replace("\n", "\\n")))
        sys.exit(1)
    s = s.replace(old, new, 1)

# 1. store.history getter — не воскрешать старое после очистки
rep('''  get history(){
    try {
      const key = "capri_hist_" + this.mode;
      const own = JSON.parse(localStorage.getItem(key) || "[]");
      if (own.length) return own;
      if (this.mode === "capri") return JSON.parse(localStorage.getItem("capri_hist") || "[]");
      return [];
    } catch { return []; }
  },''',
'''  get history(){
    try {
      const key = "capri_hist_" + this.mode;
      const raw = localStorage.getItem(key);
      if (raw === null && this.mode === "capri") return JSON.parse(localStorage.getItem("capri_hist") || "[]");
      return JSON.parse(raw || "[]");
    } catch { return []; }
  },''')

# 2. sayProactive — запоминать свои проактивные реплики в историю
rep('''function sayProactive(text){
  if (!text) return;
  bubble(text, "her");
  pushNote(text);
  try { if (ntfyCfg().on) ntfySend("Капри", text, "fox_face"); } catch (e) {}
}''',
'''function sayProactive(text){
  if (!text) return;
  bubble(text, "her");
  pushNote(text);
  try { if (ntfyCfg().on) ntfySend("Капри", text, "fox_face"); } catch (e) {}
  try { if (store.mode !== "teto"){ const h = store.history; h.push({role:"assistant", content:text}); store.history = h; } } catch (e) {}
}''')

# 3. reminders block in proactiveTick
rep('''  // напоминания из её же слов
  try {
    const rem = JSON.parse(localStorage.getItem("capri_reminders") || "[]");
    const due = rem.filter((r) => r.at <= Date.now());
    if (due.length){
      due.forEach((r) => sayProactive("Напоминаю: " + r.text));
      localStorage.setItem("capri_reminders", JSON.stringify(rem.filter((r) => r.at > Date.now())));
    }
  } catch (e) {}''',
'''  // напоминания из её же слов
  try {
    const rem = remindersLoad();
    const due = rem.filter((r) => r.at <= Date.now());
    if (due.length){
      due.forEach((r) => sayProactive("Напоминаю: " + r.text));
      remindersSave(rem.filter((r) => r.at > Date.now()));
      renderReminders();
    }
  } catch (e) {}''')

# 4. новый parseReminder + утилиты напоминаний
rep('''function parseReminder(text){
  const m = String(text).match(/напомни(?:ть)?(?:\\s+мне)?\\s+в\\s+(\\d{1,2})[:.](\\d{2})\\s+(.{2,120})/i);
  if (m){
    const d = new Date();
    d.setHours(Number(m[1]), Number(m[2]), 0, 0);
    if (d.getTime() < Date.now()) d.setDate(d.getDate() + 1);
    const rem = JSON.parse(localStorage.getItem("capri_reminders") || "[]");
    rem.push({ at: d.getTime(), text: m[3].trim() });
    localStorage.setItem("capri_reminders", JSON.stringify(rem.slice(-50)));
    return "Записала. " + m[1] + ":" + m[2] + " — " + m[3].trim();
  }
  const m2 = String(text).match(/напомни(?:ть)?(?:\\s+мне)?\\s+через\\s+(\\d{1,3})\\s*мин\\w*\\s+(.{2,120})/i);
  if (m2){
    const rem = JSON.parse(localStorage.getItem("capri_reminders") || "[]");
    rem.push({ at: Date.now() + Number(m2[1]) * 60000, text: m2[2].trim() });
    localStorage.setItem("capri_reminders", JSON.stringify(rem.slice(-50)));
    return "Через " + m2[1] + " минут. Не проспи.";
  }
  return null;
}''',
'''function remindersLoad(){ try { return JSON.parse(localStorage.getItem("capri_reminders") || "[]"); } catch (e) { return []; } }
function remindersSave(list){ try { localStorage.setItem("capri_reminders", JSON.stringify(list.slice(-50))); } catch (e) {} }
function fmtReminderTime(ts){
  const d = new Date(ts);
  return d.getDate() + "." + (d.getMonth() + 1) + " " + String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0");
}
function parseReminder(text){
  const s = String(text || "").trim();
  if (/^(?:какие|мои|список|покажи|назови)\\s+(?:у меня\\s+)?напоминани/i.test(s) || /^напоминания[?!.]*$/i.test(s)){
    const rem = remindersLoad().sort((a, b) => a.at - b.at);
    return rem.length ? "Напоминания: " + rem.map((r) => fmtReminderTime(r.at) + " — " + r.text).join("; ") + "." : "Напоминаний нет.";
  }
  const m3 = s.match(/^(?:убери|удали|отмени)\\s+напоминани\\w*\\s*(?:про\\s+|о\\s+|на\\s+)?(.*)$/i);
  if (m3){
    const rem = remindersLoad();
    const q = (m3[1] || "").trim().toLowerCase();
    const left = q ? rem.filter((r) => !String(r.text).toLowerCase().includes(q)) : [];
    remindersSave(left);
    return q ? (left.length === rem.length ? "Не нашла такого напоминания." : "Убрала.") : "Убрала все напоминания.";
  }
  const m = s.match(/напомни(?:ть)?(?:\\s+мне)?\\s+(завтра\\s+)?в\\s+(\\d{1,2})[:.](\\d{2})\\s+(.{2,120})/i);
  if (m){
    const d = new Date();
    d.setHours(Number(m[2]), Number(m[3]), 0, 0);
    if (m[1] || d.getTime() < Date.now()) d.setDate(d.getDate() + 1);
    const rem = remindersLoad();
    rem.push({ at: d.getTime(), text: m[4].trim() });
    remindersSave(rem);
    return "Записала. " + fmtReminderTime(d.getTime()) + " — " + m[4].trim();
  }
  const m2 = s.match(/напомни(?:ть)?(?:\\s+мне)?\\s+через\\s+(\\d{1,3})\\s*(мин\\w*|час\\w*|ч\\.?)\\s+(.{2,120})/i);
  if (m2){
    const n = Number(m2[1]);
    const hours = /час|\\bч/i.test(m2[2]);
    const rem = remindersLoad();
    rem.push({ at: Date.now() + n * (hours ? 3600000 : 60000), text: m2[3].trim() });
    remindersSave(rem);
    return "Через " + n + " " + (hours ? "ч" : "мин") + ". Не проспи.";
  }
  return null;
}''')

# 5. checkDates через sayProactive
rep('setTimeout(() => bubble("С днём рождения. Я помню. Не думай, что я забыла.", "her"), 2500);',
    'setTimeout(() => sayProactive("С днём рождения. Я помню. Не думай, что я забыла."), 2500);')

# 6. checkApps через sayProactive
rep('if (Math.random() < 0.6) bubble(rule.lines[Math.floor(Math.random() * rule.lines.length)], "her");',
    'if (Math.random() < 0.6) sayProactive(rule.lines[Math.floor(Math.random() * rule.lines.length)]);')

# 7. autoFact: больше шаблонов
rep('''  [/мо(?:я|й|его)\\s+(собака|кошка|кот|пёс|жена|муж|девушка|парень|мама|папа|брат|сестра)/i, (m) => "Упоминает: " + m[1]]
];''',
'''  [/мо(?:я|й|его)\\s+(собака|кошка|кот|пёс|жена|муж|девушка|парень|мама|папа|брат|сестра)/i, (m) => "Упоминает: " + m[1]],
  [/я\\s+не\\s+люблю\\s+([^.,!?]{2,60})/i, (m) => "Не любит: " + m[1].trim()],
  [/мо(?:я|й)\\s+любим(?:ая|ый|ое)\\s+([^—–\\-,.!?]{2,30})[—–\\-\\s]+([^.,!?]{2,60})/i, (m) => "Любимое " + m[1].trim() + ": " + m[2].trim()],
  [/я\\s+боюсь\\s+([^.,!?]{2,50})/i, (m) => "Боится: " + m[1].trim()],
  [/у меня\\s+(?:скоро\\s+)?день\\s+рождения[^0-9]{0,15}(\\d{1,2})[.\\/](\\d{1,2})/i, (m) => "День рождения: " + m[1] + "." + m[2]]
];''')

# 8. memoryCommand — что помню
rep('''  if (/^\\/?(что ты помнишь|память)$/.test(low))
    return store.memory.length ? "Помню: " + store.memory.join("; ") + "." : "Пока пусто.";''',
'''  if (/^\\/?(что ты помнишь|что ты обо мне знаешь|память)$/.test(low)){
    const parts = [];
    const prof = String(localStorage.getItem("capri_profile") || "").trim();
    if (prof) parts.push("профиль: " + prof);
    const facts = factsLoad().slice(-10);
    if (facts.length) parts.push(facts.join("; "));
    if (store.memory.length) parts.push(store.memory.join("; "));
    return parts.length ? "Помню: " + parts.join(". ") + "." : "Пока пусто.";
  }''')

# 9. weekRecap — новые названия настроений
rep('  const names = {1:"злость",2:"усталость",3:"обычное",4:"радость",5:"любовь"};',
    '  const names = MOOD_NAME;')

# 10. sound toggle — гасить и очередь
rep('''  if (store.tts === "0"){
    try { if (synth) synth.cancel(); } catch (e) {}
    try { if (currentSrc) { currentSrc.pause(); currentSrc = null; } } catch (e) {}
  }''',
'''  if (store.tts === "0"){
    try { stopSpeaking(); } catch (e) {}
  }''')

# 11. activateTab — сохранять вкладку, не прятать кнопку
rep('''function activateTab(name){
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  document.querySelectorAll(".pane").forEach((p) => p.classList.toggle("active", p.id === "pane-" + name));
  if (name === "mem") renderMemList();
  if (name === "live") activity.refresh();
  const saveBtn = document.getElementById("save");
  if (saveBtn) saveBtn.hidden = name !== "voice";
  if (name === "about") renderStats();
}''',
'''function activateTab(name){
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  document.querySelectorAll(".pane").forEach((p) => p.classList.toggle("active", p.id === "pane-" + name));
  try { localStorage.setItem("capri_last_tab", name); } catch (e) {}
  if (name === "mem"){ renderMemList(); renderReminders(); }
  if (name === "live") activity.refresh();
  if (name === "about") renderStats();
}''')

# 12. openSettings — правильная вкладка
rep('''function openSettings(){
  try { activateTab("voice"); } catch (e) {}''',
'''function openSettings(){
  try { activateTab(store.key ? (localStorage.getItem("capri_last_tab") || "voice") : "keys"); } catch (e) {}''')

# 13. clearHist / clearMem
rep('''$("clearHist").onclick = () => { store.history = []; chat.innerHTML = ""; bubble("История очищена.", "sys"); };
$("clearMem").onclick = () => { store.memory = []; bubble("Забыла всё, что знала о тебе.", "sys"); };''',
'''$("clearHist").onclick = () => {
  store.history = [];
  try { localStorage.removeItem("capri_hist"); } catch (e) {}
  chat.innerHTML = "";
  lastDayLabel = "";
  bubble("История очищена.", "sys");
};
$("clearMem").onclick = () => {
  store.memory = [];
  try {
    ["capri_facts","capri_profile","capri_keys","capri_diary","capri_habits","capri_dates","capri_reminders","capri_moodhist"].forEach((k) => localStorage.removeItem(k));
  } catch (e) {}
  if ($("keyMem")) $("keyMem").value = "";
  if ($("profileBox")) $("profileBox").value = "";
  if ($("diaryToday")) $("diaryToday").value = "";
  try { renderFacts(); renderMemList(); renderReminders(); } catch (e) {}
  bubble("Забыла всё, что знала о тебе.", "sys");
};''')

# 14. #selfie bug — проверять сырой ответ
rep('    const withSelfie = /#selfie\\b/i.test(rawAnswer);',
    '    const withSelfie = /#selfie\\b/i.test(String(raw || ""));')

# 15. switchMode — восстанавливать лицо настроения
rep('''  document.querySelectorAll("#modeButtons button").forEach((b) => b.classList.toggle("on", b.dataset.mode === m));
  renderHistory();''',
'''  document.querySelectorAll("#modeButtons button").forEach((b) => b.classList.toggle("on", b.dataset.mode === m));
  renderHistory();
  try { if (m !== "teto") mood.render(); } catch (e) {}''')

# 16. setAdult тост
rep('  try { toast(v === "1" ? "Включил 18+" : "Выключил 18+, матов не будет"); } catch (e) {}',
    '  try { toast(v === "1" ? "18+ включено" : "18+ выключено — матов не будет"); } catch (e) {}')

# 17. разделитель дня в чате
rep('''function bubble(text, kind, opts){
  const d = document.createElement("div");
  d.className = "msg " + kind;''',
'''let lastDayLabel = "";
function bubble(text, kind, opts){
  if (kind !== "sys"){
    const ds = new Date().toDateString();
    if (ds !== lastDayLabel){
      lastDayLabel = ds;
      const dl = document.createElement("div");
      dl.className = "day";
      dl.textContent = (ds === new Date().toDateString()) ? "сегодня" : ds;
      chat.appendChild(dl);
    }
  }
  const d = document.createElement("div");
  d.className = "msg " + kind;''')

rep('''function renderHistory(){
  chat.innerHTML = "";''',
'''function renderHistory(){
  chat.innerHTML = "";
  lastDayLabel = "";''')

# 18. HTML: блок напоминаний в панели памяти
rep('''      <div class="row"><button class="act" id="habitsDone" type="button">Отметить день</button></div>
      <label>Что она о тебе помнит</label>''',
'''      <div class="row"><button class="act" id="habitsDone" type="button">Отметить день</button></div>
      <label>Напоминания</label>
      <div class="memlist" id="remList"></div>
      <label>Что она о тебе помнит</label>''')

# 19. renderReminders
rep('''function renderStats(){
  const box = $("statsBox");''',
'''function renderReminders(){
  const box = $("remList");
  if (!box) return;
  let rem = [];
  try { rem = remindersLoad(); } catch (e) {}
  rem.sort((a, b) => a.at - b.at);
  box.innerHTML = "";
  if (!rem.length){
    box.innerHTML = '<div class="hint">Пока нет. Скажи ей: «напомни в 18:00 выпить воды».</div>';
    return;
  }
  rem.forEach((r) => {
    const row = document.createElement("div");
    row.className = "memitem";
    const span = document.createElement("span");
    span.textContent = fmtReminderTime(r.at) + " — " + r.text;
    const del = document.createElement("button");
    del.textContent = "✕";
    del.title = "Убрать";
    del.onclick = () => {
      const left = remindersLoad().filter((x) => !(x.at === r.at && x.text === r.text));
      remindersSave(left);
      renderReminders();
    };
    row.appendChild(span);
    row.appendChild(del);
    box.appendChild(row);
  });
}

function renderStats(){
  const box = $("statsBox");''')

# 20. приветствие после долгого отсутствия
rep('''// ---------- запуск ----------
(function init(){''',
'''// ---------- приветствие после долгого отсутствия ----------
function maybeWelcomeBack(){
  try {
    if (store.mode !== "capri") return;
    const now = Date.now();
    const prev = Number(localStorage.getItem("capri_last_seen") || 0);
    if (!prev) return;
    const gap = (now - prev) / 3600000;
    if (gap < 6) return;
    const stamp = "capri_welcome_" + new Date().toDateString();
    if (localStorage.getItem(stamp)) return;
    localStorage.setItem(stamp, "1");
    const h = new Date().getHours();
    let line;
    if (h >= 5 && h < 12) line = "О, пришёл. Доброе утро.";
    else if (h >= 12 && h < 18) line = "Явился. Добрый день.";
    else if (h >= 18 && h < 23) line = "Ты вернулся. Добрый вечер.";
    else line = "Не спится? Я тут.";
    setTimeout(() => { if (!busy) sayProactive(line); }, 1800);
  } catch (e) {}
}
document.addEventListener("visibilitychange", () => {
  try {
    if (document.visibilityState === "hidden"){
      localStorage.setItem("capri_last_seen", String(Date.now()));
    } else {
      maybeWelcomeBack();
      localStorage.setItem("capri_last_seen", String(Date.now()));
      proactiveTick();
    }
  } catch (e) {}
});
window.addEventListener("pagehide", () => { try { localStorage.setItem("capri_last_seen", String(Date.now())); } catch (e) {} });

// ---------- запуск ----------
(function init(){''')

# init: приветствие и метка
rep('''  renderHistory();
  if (!store.key){''',
'''  renderHistory();
  maybeWelcomeBack();
  try { localStorage.setItem("capri_last_seen", String(Date.now())); } catch (e) {}
  if (!store.key){''')

# 21. iOS-мета
rep('''<meta name="theme-color" content="#000000">''',
'''<meta name="theme-color" content="#000000">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">''')

io.open(fn, "w", encoding="utf-8", newline="").write(s)
print("index.html patched, len", len(s))
