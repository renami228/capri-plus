import io
p="index.html"; s=io.open(p,encoding="utf-8").read()

# speakGen объявляем до использования
s = s.replace('''let speakGen = 0;

function speak(text){''','''function speak(text){''')
s = s.replace('''function stopSpeaking(){''','''let speakGen = 0;

function stopSpeaking(){''')

# таймаут запроса к модели
s = s.replace('''async function askModel(payload, onDelta){
  const r = await fetch(API_BASE + "/chat/completions", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Authorization": "Bearer " + store.key },
    body: JSON.stringify(Object.assign({}, payload, { stream: true }))
  });''','''async function askModel(payload, onDelta){
  const ctrl = new AbortController();
  const timer = setTimeout(() => { try { ctrl.abort(); } catch (e) {} }, 60000);
  let r;
  try {
    r = await fetch(API_BASE + "/chat/completions", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + store.key },
      body: JSON.stringify(Object.assign({}, payload, { stream: true })),
      signal: ctrl.signal
    });
  } catch (err) {
    clearTimeout(timer);
    if (err && err.name === "AbortError") throw new Error("Модель не ответила за минуту. Попробуй ещё раз.");
    throw err;
  }
  clearTimeout(timer);''')

io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
