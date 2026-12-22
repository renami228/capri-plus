import io
p="index.html"; s=io.open(p,encoding="utf-8").read()

# 1) пустой ответ: второй шанс + понятная подстраховка вместо «…»
old = '''    const rawAnswer = clean(raw);
    if (!rawAnswer) throw new Error("Пустой ответ, спроси ещё раз.");'''
new = '''    let rawAnswer = clean(raw);
    try { localStorage.setItem("capri_last_raw", String(raw || "").slice(0, 400)); } catch (e) {}
    if (!rawAnswer){
      try {
        const retryRaw = await askModel({
          model: store.model, temperature: 0.95, max_tokens: 500,
          messages: [...trimHistory(history),
            { role: "user", content: "Ответь обычным текстом, без ремарок в скобках и без «…». Просто скажи что-нибудь по-человечески." }]
        }, () => {});
        rawAnswer = clean(retryRaw);
        try { localStorage.setItem("capri_last_raw", String(retryRaw || "").slice(0, 400)); } catch (e) {}
      } catch (e) {}
    }
    if (!rawAnswer) rawAnswer = "Я тут. Зависла на секунду — повтори?";'''
assert old in s
s = s.replace(old, new, 1)

# 2) голос: генерация, предзагрузка, без чужого голоса по умолчанию
old_speak = '''function speak(text){
  if (!text || store.tts !== "1") return;
  if (document.body.dataset.mode === "teto") return;
  stopSpeaking();
  avatar.classList.add("speaking");
  setStatus("говорит");
  const line = moodVoice(text);
  const done = () => { avatar.classList.remove("speaking"); setStatus("в сети"); };
  try { voicePrelude(); } catch (e) {}
  const start = () => speakCapri(line).then(done).catch(e => {
    console.warn("Голос Капри не сработал, перехожу на системный:", e);
    speakSystem(line).finally(done);
  });
  setTimeout(start, 180);
}'''

new_speak = '''let speakGen = 0;

function speak(text){
  if (!text || store.tts !== "1") return;
  if (document.body.dataset.mode === "teto") return;
  stopSpeaking();
  const gen = ++speakGen;
  avatar.classList.add("speaking");
  setStatus("говорит");
  const line = moodVoice(text);
  const done = () => { if (gen === speakGen){ avatar.classList.remove("speaking"); setStatus("в сети"); } };
  try { voicePrelude(); } catch (e) {}
  const allowFallback = localStorage.getItem("capri_voice_fallback") === "1";
  const start = () => speakCapri(line, gen).then(done).catch(e => {
    if (gen !== speakGen) return done();
    console.warn("Голос Капри не пришёл:", e);
    if (allowFallback) speakSystem(line).finally(done);
    else done();
  });
  setTimeout(() => { if (gen === speakGen) start(); }, 60);
}'''
assert old_speak in s
s = s.replace(old_speak, new_speak, 1)

# 3) speakCapri: предзагрузка следующего куска
old_cap = '''async function speakCapri(text){
  for (const part of splitSpeech(text, 170)){
    const buf = await rvAudio(part);
    await playMono(applyFx(bufferToMono(buf), buf.sampleRate, store.fx), buf.sampleRate);
  }
}'''
new_cap = '''async function speakCapri(text, gen){
  const parts = splitSpeech(text, 120);
  if (!parts.length) return;
  let pending = rvAudio(parts[0]).catch(() => null);
  for (let i = 0; i < parts.length; i++){
    const buf = await pending;
    if (gen !== undefined && gen !== speakGen) return;
    if (!buf) throw new Error("voice chunk failed");
    pending = i + 1 < parts.length ? rvAudio(parts[i + 1]).catch(() => null) : null;
    await playMono(applyFx(bufferToMono(buf), buf.sampleRate, store.fx), buf.sampleRate);
    if (gen !== undefined && gen !== speakGen) return;
  }
}'''
assert old_cap in s
s = s.replace(old_cap, new_cap, 1)

# 4) stopSpeaking обрывает и очередь
s = s.replace('''function stopSpeaking(){
  if (currentSrc){ try { currentSrc.stop(); } catch(e){} currentSrc = null; }
  if (synth) synth.cancel();
}''','''function stopSpeaking(){
  speakGen++;
  if (currentSrc){ try { currentSrc.stop(); } catch(e){} currentSrc = null; }
  if (synth) synth.cancel();
}''',1)

# 5) чекбокс системного голоса
s = s.replace('''      <label class="chk"><input type="checkbox" id="earOn"> Слушать эфир''',
'''      <label class="chk"><input type="checkbox" id="voiceFallback"> Если её голос не пришёл — читать системным голосом</label>
      <label class="chk"><input type="checkbox" id="earOn"> Слушать эфир''',1)

# 6) привязка чекбокса
s = s.replace('''$("ttsOn").checked = store.tts === "1";''',
'''$("ttsOn").checked = store.tts === "1";
if ($("voiceFallback")){
  $("voiceFallback").checked = localStorage.getItem("capri_voice_fallback") === "1";
  $("voiceFallback").onchange = () => localStorage.setItem("capri_voice_fallback", $("voiceFallback").checked ? "1" : "0");
}''',1)

io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
