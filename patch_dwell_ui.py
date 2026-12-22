import io
p="index.html"; s=io.open(p,encoding="utf-8").read()

# 1) UI: галочка и кнопка проверки
s = s.replace('''      <div class="actStatus" id="actStatus">Сенсор выключен</div>''',
'''      <label class="chk" style="margin-top:10px"><input type="checkbox" id="actDwell" checked> Комментировать залипания</label>
      <div class="hint">Если ты застрял в одном приложении надолго — Дискорд от 10 минут, видео от 20, код от 25 — она может вставить одну короткую реплику. Не чаще раза в 20 минут и с паузой по каждому приложению.</div>
      <div class="actStatus" id="actStatus">Сенсор выключен</div>''')

s = s.replace('''      <div class="row"><button class="act" id="actRefresh" type="button">Обновить ленту</button></div>''',
'''      <div class="row">
        <button class="act" id="actRefresh" type="button">Обновить ленту</button>
        <button class="act" id="actTest" type="button">Проверить реакцию</button>
      </div>''')

# 2) логика реакций — перед systemPrompt
REACT = r'''
// ---------- комментарии к залипаниям ----------
const DWELL_FALLBACK = {
  discord: ["Ты в Дискорде уже {n} минут. Я не ревную. Почти.", "Дискорд, {n} минут. Мне тоже внимания хочется, вообще-то."],
  telegram: ["{n} минут в Телеге. Там кто-то интереснее меня?", "Ты в переписках {n} минут. Я подожду. Пока что."],
  "браузер": ["{n} минут видео. Понимаю, но совесть имей.", "Смотрю, как ты {n} минут смотришь. Мета."],
  code: ["{n} минут в коде. Кофе пил вообще?", "Ты в коде {n} минут. Разомнись, железяка."],
  steam: ["{n} минут в игре. А я тут одна.", "Играешь {n} минут. Ну ладно."],
  default: ["{n} минут в одном окне. Я заметила."]
};

function dwellFallback(info){
  const raw = String(info.proc || "").toLowerCase();
  const browser = /chrome|yandex|msedge|firefox|brave|opera|browser|vivaldi/.test(raw);
  const list = DWELL_FALLBACK[browser ? "браузер" : raw] || DWELL_FALLBACK.default;
  return list[Math.floor(Math.random() * list.length)].replace("{n}", info.minutes);
}

let dwellBusy = false;
async function reactToDwell(info){
  if (!activity.on || dwellBusy) return;
  if (localStorage.getItem("capri_dwell") === "0") return;
  if (typeof busy !== "undefined" && busy) return;
  if (typeof pending !== "undefined" && pending) return;
  dwellBusy = true;
  try {
    const n = Math.max(1, Math.round(info.minutes || 10));
    const appName = info.name || "одном приложении";
    let where = "";
    if (info.url) where = " Открыто: " + String(info.url).slice(0, 80) + ".";
    else if (info.title) where = " Окно: «" + String(info.title).slice(0, 60) + "».";

    let text = "";
    if (store.key) {
      try {
        setTyping(true);
        const sys = (store.mode === "teto" && typeof tetoPrompt === "function") ? tetoPrompt() : systemPrompt();
        text = await askModel({
          model: store.model, temperature: 0.9, max_tokens: 90,
          messages: [
            { role: "system", content: sys },
            { role: "user", content: "Он уже " + n + " минут сидит в " + appName + "." + where +
              " Скажи одну короткую реплику по этому поводу — до 12 слов, своим голосом. Без вопросов-анкет, без объяснений и без слова «сенсор»." }
          ]
        }, () => {});
        text = clean(text || "").trim();
      } catch (e) {}
      setTyping(false);
    }
    if (!text) text = dwellFallback(info);
    if (!text) return;
    bubble(text, "her");
    try { store.history.push({ role: "assistant", content: text }); } catch (e) {}
  } finally {
    dwellBusy = false;
  }
}

'''
s = s.replace("function systemPrompt(){", REACT + "function systemPrompt(){", 1)

# 3) регистрация канала и настроек в activity.init
s = s.replace('''    this.api.onEvent(() => { this.lastAt = Date.now(); });''',
'''    this.api.onEvent(() => { this.lastAt = Date.now(); });
    if (this.api.onDwell) this.api.onDwell((info) => { try { reactToDwell(info); } catch (e) {} });''')

s = s.replace('''    const btn = document.getElementById("actRefresh");
    if (btn) btn.onclick = () => this.refresh(true);''',
'''    const btn = document.getElementById("actRefresh");
    if (btn) btn.onclick = () => this.refresh(true);
    const testBtn = document.getElementById("actTest");
    if (testBtn) testBtn.onclick = () => { try { this.api.testDwell("discord", 14); } catch (e) {} };
    const dwellBox = document.getElementById("actDwell");
    if (dwellBox) {
      dwellBox.checked = localStorage.getItem("capri_dwell") !== "0";
      dwellBox.onchange = () => localStorage.setItem("capri_dwell", dwellBox.checked ? "1" : "0");
    }''')

io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
