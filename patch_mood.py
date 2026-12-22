# -*- coding: utf-8 -*-
import io, sys

fn = "index.html"
s = io.open(fn, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"

start = s.index("// ---------- настроение ----------")
end_marker = 'setInterval(() => { try { mood.compute(); mood.render(); mood.save(); } catch (e) {} }, 60000);'
end = s.index(end_marker) + len(end_marker)

NEW = r'''// ---------- настроение ----------
const MOOD_NAME = {1:"раздражение",2:"тихая",3:"обычное",4:"игривое",5:"нежность"};
const MOOD_COLOR = {1:"#ff1a3c",2:"#ff8a3c",3:"#ff2e63",4:"#7dff6a",5:"#ff6bd6"};
const MOOD_FACE = {1:"her-sad.png",2:"her-sad.png",3:"her-good.png",4:"her-good.png",5:"her-good.png"};
const MOOD_RULE = {
  1:"Ты сейчас раздражена: отвечаешь коротко и сухо, без шуток, без сюсюканья. Не устраивай сцену и не подчёркивай обиду — просто колко и по делу.",
  2:"Ты сейчас тихая: говоришь медленнее и вяло, без запала, будто думаешь о чём-то своём. Не огрызайся и не шути, но и не будь грубой.",
  3:"Обычное живое настроение: говоришь как есть, свободно, по ситуации.",
  4:"Тебе сейчас весело и игриво: отвечаешь быстро, с искоркой, можешь легко подшутить или предложить что-нибудь. Без нажима.",
  5:"Ты сейчас тёплая и нежная: говоришь мягко, ласково, без колкостей. Можно назвать его ласково, если уместно. Две-три фразы, не растягивай."
};
const PRAISE_RE = /(умниц|молодец|люблю|обожаю|красив|прелест|зайчик|зая|солнц|котик|любимая|хорошая|лучшая|классн|крутая|милая|спасибо|обнима|целу)/i;
const OFFEND_RE = /(дура|тупая|идиотка|заткнись|отвали|ненавижу|бесишь|отстой|глупая)/i;
const MOOD_TONE = {
  sharp: /(дура|тупая|идиотка|заткнись|отвали|ненавижу|бесишь|отстой|глупая|молчи|ты бесполезн|опять ты|ну и тупая|издеваешься)/i,
  sad: /(устал|не могу больше|всё бесит|надоело|плохо|грустн|депресс|тяжело|хреново|паник|страшно|тревог|провал|не получилось|не вышло|скучно|одиноко|болит|умер|потерял)/i,
  warm: /(ахах|хаха|хех|лол|ору|ржу|\bxd\b|\)\)|😂|🤣|❤|💜|класс|круто|супер|ура|получилось|получил|сдал|сдала|победа|наконец|люблю|обожаю|милая|спасибо|молодец|красив|зайчик|зая|солнц|котик|хорош|отлично|рад|счастлив|весело)/i
};
const MOOD_CAND = {
  sharp: [1, 2, 3],
  sad: [2, 3],
  warm: [3, 4, 4, 5],
  neutral: [2, 3, 4, 4]
};
const MOOD_SHIFT_P = { sharp: 0.2, sad: 0.45, warm: 0.6, neutral: 0.5 };

const mood = {
  s: { l: 3, t: Date.now(), a: 0, i: 0, o: false, n: 0 },
  load(){
    try {
      const r = JSON.parse(localStorage.getItem("capri_mood") || "null");
      if (r && r.l) this.s = { l: r.l | 0, t: r.t || Date.now(), a: r.a | 0, i: r.i | 0, o: !!r.o, n: r.n | 0 };
    } catch (e) {}
  },
  save(){
    try { localStorage.setItem("capri_mood", JSON.stringify(this.s)); } catch (e) {}
  },
  gapH(){ return (Date.now() - this.s.t) / 3600000; },

  decay(){
    const g = this.gapH();
    if (g <= 0) return;
    this.s.a = Math.max(0, Math.round(this.s.a - g * 5));
    this.s.i = Math.max(0, Math.round(this.s.i - g * 12));
    if (g >= 1 && this.s.o) this.s.o = false;
  },

  toneOf(t){
    if (MOOD_TONE.sharp.test(t)) return "sharp";
    if (MOOD_TONE.sad.test(t)) return "sad";
    if (MOOD_TONE.warm.test(t)) return "warm";
    return "neutral";
  },

  levelFor(g){
    const s = this.s;
    if (s.o || s.i >= 70) return 1;
    if (s.a >= 55) return 5;
    if (s.a >= 25) return 4;
    if (s.i >= 35 || g >= 8) return 2;
    return 3;
  },

  roll(base, tone){
    if (this.s.o) return base;
    if (Math.random() >= (MOOD_SHIFT_P[tone] || 0.5)) return base;
    const cand = (MOOD_CAND[tone] || MOOD_CAND.neutral).filter((x) => x !== base);
    return cand.length ? cand[Math.floor(Math.random() * cand.length)] : base;
  },

  compute(){
    this.decay();
    const g = this.gapH();
    if (!this.s.o && g >= 8 && this.s.l > 2) this.s.l = 2;
    return this.s.l;
  },

  note(text){
    const t = String(text || "").trim().toLowerCase();
    if (!t) return;
    this.decay();
    const s2 = this.s;
    const gap = this.gapH();
    s2.n = (s2.n || 0) + 1;

    // обида — только на прямую грубость
    if (OFFEND_RE.test(t)) { s2.o = true; s2.i = Math.min(100, s2.i + 45); s2.a = Math.max(0, s2.a - 20); }

    // похвала, тепло, ласка
    const praise = t.match(PRAISE_RE);
    if (praise) { s2.a = Math.min(100, s2.a + 18); s2.i = Math.max(0, s2.i - 12); s2.o = false; }

    // смех, эмодзи, «))» — ей приятно
    if (/(ахах|хаха|хех|лол|ору|ржу|\bxd\b|\)\)|😂|🤣|❤|💜)/i.test(t)) {
      s2.a = Math.min(100, s2.a + 7); s2.i = Math.max(0, s2.i - 5);
    }

    // приказы и грубость без прямого оскорбления — чуть раздражают
    if (/(заткнись|молчи|быстро|давай быстрее|ты бесполезн|ты не понимаешь|опять ты|ну и тупая)/i.test(t)) {
      s2.i = Math.min(100, s2.i + 12); s2.a = Math.max(0, s2.a - 5);
      if (/заткнись|ты бесполезн|опять ты/i.test(t)) s2.o = true;
    }

    // благодарность и извинения — греют
    if (/(спасибо|благодар|прости|извини|ты лучшая|ты классная)/i.test(t)) {
      s2.a = Math.min(100, s2.a + 10); s2.i = Math.max(0, s2.i - 8); s2.o = false;
    }

    // длинное живое сообщение — ей интересно
    if (t.length > 220) { s2.a = Math.min(100, s2.a + 6); }

    // долгая тишина больше не злит — просто слегка остужает
    if (gap >= 3) s2.a = Math.max(0, s2.a - 6);

    s2.t = Date.now();
    const tone = this.toneOf(t);
    let lvl = this.levelFor(gap);
    lvl = this.roll(lvl, tone);
    s2.l = lvl;
    this.save();
    this.render();
  },
  render(){
    const l = this.s.l;
    const face = document.getElementById("face");
    if (face && document.body.dataset.mode === "teto") return;
    if (face) {
      const want = MOOD_FACE[l];
      if (!(face.getAttribute("src") || "").endsWith(want)) face.setAttribute("src", want);
    }
    document.documentElement.style.setProperty("--mood", MOOD_COLOR[l]);
    const bar = document.getElementById("moodBar");
    if (bar) [...bar.children].forEach((el, i) => el.classList.toggle("on", i === l - 1));
    const nm = document.getElementById("moodName");
    if (nm) nm.textContent = MOOD_NAME[l];
    try {
      const key = "capri_moodhist";
      const h = JSON.parse(localStorage.getItem(key) || "{}");
      const day = new Date().toISOString().slice(0, 10);
      h[day] = h[day] || {};
      h[day][l] = (h[day][l] || 0) + 1;
      localStorage.setItem(key, JSON.stringify(h));
    } catch (e) {}
    if (bar) bar.title = "тепло " + this.s.a + " / раздражение " + this.s.i + " / тишина " + (this.gapH() < 1 ? Math.round(this.gapH() * 60) + " мин" : this.gapH().toFixed(1) + " ч");
  },
  retired_compute(){ return 0; }
};
mood.load();
mood.compute();
try { mood.render(); } catch (e) {}
setInterval(() => { try { mood.compute(); mood.render(); mood.save(); } catch (e) {} }, 60000);'''

if "\r\n" in s:
    NEW = NEW.replace("\n", "\r\n")
s = s[:start] + NEW + s[end:]

old_prompt = '  p.push("Твоё настроение прямо сейчас: " + MOOD_NAME[lvl] + ". " + MOOD_RULE[lvl]);'
new_prompt = '  p.push("Твоё настроение прямо сейчас: " + MOOD_NAME[lvl] + ". " + MOOD_RULE[lvl] + " Настроение может смениться внезапно и без причины — не объясняй это и не извиняйся за него; отвечай из того состояния, которое указано здесь.");'
assert s.count(old_prompt) == 1
s = s.replace(old_prompt, new_prompt)

old_sys = "Ты язвительная, но на самом деле привязана к нему. Говоришь живо, по-своему, без пафоса."
new_sys = "Ты живая и разная: можешь быть колкой, тёплой, тихой или игривой — смотря какое сейчас настроение. Ты привязана к нему, но не обязана подкалывать в каждом сообщении. Говоришь живо, по-своему, без пафоса."
assert s.count(old_sys) == 1
s = s.replace(old_sys, new_sys)

io.open(fn, "w", encoding="utf-8", newline="").write(s)
print("ok", len(s))
