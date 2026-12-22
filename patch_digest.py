import io
p="index.html"; s=io.open(p,encoding="utf-8").read()

s = s.replace('''      <div class="actFeed" id="actFeed">''',
'''      <div class="actDigest" id="actDigest"></div>
      <div class="actFeed" id="actFeed">''')

s = s.replace('''  .actFeed{display:flex;''',
'''  .actDigest{margin-top:10px;font:11.5px/1.5 "Consolas",monospace;color:#8f8f8f;white-space:pre-wrap;
    border-left:2px solid rgba(255,255,255,.25);padding:2px 0 2px 10px;max-height:150px;overflow:auto}
  .actDigest:empty{display:none}
  .actFeed{display:flex;''')

s = s.replace('''    if (!feed) return;''',
'''    const dig = document.getElementById("actDigest");
    if (dig) dig.textContent = this.on && this.digest ? "Она сейчас знает:\\n" + this.digest : "";
    if (!feed) return;''')

io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
