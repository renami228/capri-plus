import io
p="index.html"; s=io.open(p,encoding="utf-8").read()
s = s.replace('''  if (name === "mem") renderMemList();
  if (name === "live") activity.refresh();''',
'''  if (name === "mem") renderMemList();
  if (name === "live") activity.refresh();
  const saveBtn = document.getElementById("save");
  if (saveBtn) saveBtn.hidden = name !== "voice";''')
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
