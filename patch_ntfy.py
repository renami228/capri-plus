import io
p="index.html"; s=io.open(p,encoding="utf-8").read()

# 1) вкладка
s = s.replace('<button class="tab" data-tab="about">О себе</button>',
              '<button class="tab" data-tab="push">Пуши</button>\n    <button class="tab" data-tab="about">О себе</button>', 1)

# 2) панель
PANE = '''    <div class="pane" id="pane-push">
      <label class="chk"><input type="checkbox" id="ntfyOn"> Присылать уведомления через ntfy</label>
      <div class="hint">Работает, пока Капри открыта или висит в фоне. Поставь приложение ntfy и подпишись на тему ниже — тогда сообщения приходят как обычные пуши телефона.</div>
      <label for="ntfyTopic">Тема — это как пароль, никому не показывай</label>
      <div class="row">
        <input id="ntfyTopic" type="text" placeholder="capri-…" autocomplete="off" style="flex:1">
        <button class="act" id="ntfyTopicGen" type="button">Новая</button>
      </div>
      <label for="ntfyServer">Сервер ntfy</label>
      <input id="ntfyServer" type="text" placeholder="https://ntfy.sh" autocomplete="off">
      <label for="ntfySilentH">Если молчишь — уведомить через (часов)</label>
      <input id="ntfySilentH" type="number" min="1" max="24" step="1">
      <div class="row">
        <button class="act" id="ntfyTest" type="button">Проверить</button>
        <button class="act" id="ntfyCopy" type="button">Скопировать тему</button>
      </div>
      <div class="hint" id="ntfyLink"></div>
    </div>

'''
s = s.replace('    <div class="pane" id="pane-live">', PANE + '    <div class="pane" id="pane-live">', 1)

# 3) функции ntfy — перед блоком проактивности
NTFY = r'''
// ---------- ntfy-уведомления ----------
function ntfyCfg(){
  return {
    on: localStorage.getItem("capri_ntfy_on") === "1",
    topic: String(localStorage.getItem("capri_ntfy_topic") || "").trim(),
    server: String(localStorage.getItem("capri_ntfy_server") || "https://ntfy.sh").trim().replace(/\/+$/, ""),
    silentH: Math.max(1, Number(localStorage.getItem("capri_ntfy_silent_h") || 3))
  };
}
function ntfyGenTopic(){
  const rnd = Array.from(crypto.getRandomValues(new Uint8Array(8))).map((b) => b.toString(16).padStart(2, "0")).join("");
  return "capri-" + rnd;
}
async function ntfySend(title, message, tags, force){
  const c = ntfyCfg();
  if (!force && !c.on) return false;
  if (!c.topic) return false;
  const url = c.server + "/" + encodeURIComponent(c.topic) + "/publish?title=" + encodeURIComponent(title || "Капри") +
    "&priority=3" + (tags ? "&tags=" + encodeURIComponent(tags) : "");
  try {
    const r = await fetch(url, { method: "POST", body: String(message || "") });
    return r.ok;
  } catch (e) { return false; }
}
function ntfySilentCheck(idleH){
  const c = ntfyCfg();
  if (!c.on || !c.topic) return;
  if (idleH < c.silentH) return;
  const lastNote = Number(localStorage.getItem("capri_ntfy_silent_at") || 0);
  if (Date.now() - lastNote < 10 * 3600000) return;
  localStorage.setItem("capri_ntfy_silent_at", String(Date.now()));
  const lines = [
    "Ты молчишь уже " + Math.round(idleH) + " ч. Я тут, между прочим.",
    Math.round(idleH) + " часов тишины. Я всё ещё помню, как тебя зовут.",
    "Уже " + Math.round(idleH) + " ч, а от тебя ни строчки. Ну и ладно. Напиши хоть что-нибудь."
  ];
  ntfySend("Капри", lines[Math.floor(Math.random() * lines.length)], "fox_face");
}
'''
s = s.replace("// ---------- проактивность ----------", NTFY + "\n// ---------- проактивность ----------", 1)

# 4) зеркалим проактивные сообщения в ntfy
s = s.replace('''function sayProactive(text){
  if (!text) return;
  bubble(text, "her");
  pushNote(text);
}''','''function sayProactive(text){
  if (!text) return;
  bubble(text, "her");
  pushNote(text);
  try { if (ntfyCfg().on) ntfySend("Капри", text, "fox_face"); } catch (e) {}
}''',1)

# 5) проверка молчания в тике
s = s.replace('''  if (idleH >= 6 && onceToday("silent")){
    sayProactive(PROACTIVE.silent[Math.floor(Math.random()*PROACTIVE.silent.length)]);
  }''','''  if (idleH >= 6 && onceToday("silent")){
    sayProactive(PROACTIVE.silent[Math.floor(Math.random()*PROACTIVE.silent.length)]);
  }
  try { ntfySilentCheck(idleH); } catch (e) {}''',1)

# 6) при новом сообщении пользователя сбрасываем флаг ntfy-молчания
s = s.replace('''function setLastUser(ts){ try { localStorage.setItem("capri_last_user", String(ts || Date.now())); } catch (e) {} }''',
'''function setLastUser(ts){
  try {
    localStorage.setItem("capri_last_user", String(ts || Date.now()));
    localStorage.removeItem("capri_ntfy_silent_at");
  } catch (e) {}
}''',1)

# 7) UI-инициализация
UI = r'''
// ---------- настройки ntfy ----------
(function(){
  const $t = $("ntfyTopic"), $s = $("ntfyServer"), $h = $("ntfySilentH"), $on = $("ntfyOn"), $link = $("ntfyLink");
  if (!$t || !$s || !$h || !$on) return;
  const c = ntfyCfg();
  if (!c.topic){ localStorage.setItem("capri_ntfy_topic", ntfyGenTopic()); }
  const c2 = ntfyCfg();
  $t.value = c2.topic;
  $s.value = c2.server;
  $h.value = c2.silentH;
  $on.checked = c2.on;
  const paint = () => {
    const cc = ntfyCfg();
    if ($link) $link.textContent = cc.topic ? ("Приложение ntfy → «Подписаться на тему» → " + cc.topic + " · сервер " + cc.server + ". Или открой " + cc.server + "/" + cc.topic + " в браузере и разреши уведомления.") : "";
  };
  paint();
  $t.oninput = () => { localStorage.setItem("capri_ntfy_topic", $t.value.trim()); paint(); };
  $s.oninput = () => { localStorage.setItem("capri_ntfy_server", $s.value.trim() || "https://ntfy.sh"); paint(); };
  $h.oninput = () => { localStorage.setItem("capri_ntfy_silent_h", String(Math.max(1, Number($h.value) || 3))); };
  $on.onchange = () => { localStorage.setItem("capri_ntfy_on", $on.checked ? "1" : "0"); };
  $("ntfyTopicGen").onclick = () => { const t = ntfyGenTopic(); $t.value = t; localStorage.setItem("capri_ntfy_topic", t); paint(); };
  $("ntfyCopy").onclick = () => {
    try { navigator.clipboard.writeText($t.value); toast("Тема скопирована"); } catch (e) { toast("Не вышло скопировать", "err"); }
  };
  $("ntfyTest").onclick = async () => {
    if (!$t.value.trim()){ toast("Сначала нужна тема", "err"); return; }
    const ok = await ntfySend("Капри", "Проверка связи. Это я.", "fox_face", true);
    toast(ok ? "Отправила! Проверь телефон." : "Не дошло: сервер недоступен", ok ? "ok" : "err");
  };
})();
'''
s = s.replace('''setInterval(proactiveTick, 60000);''', UI + '''setInterval(proactiveTick, 60000);''', 1)

io.open(p,"w",encoding="utf-8").newline=""
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
