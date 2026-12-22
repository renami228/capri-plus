import io
p="index.html"; s=io.open(p,encoding="utf-8").read()
s = s.replace('''      const box = document.getElementById("actOn");
      if (box) { box.disabled = true; box.checked = false; }
      this.render();''',
'''      const box = document.getElementById("actOn");
      if (box) { box.disabled = true; box.checked = false; }
      const dwell = document.getElementById("actDwell");
      if (dwell && dwell.parentElement) dwell.parentElement.style.display = "none";
      const testBtn = document.getElementById("actTest");
      if (testBtn) testBtn.style.display = "none";
      const refreshBtn = document.getElementById("actRefresh");
      if (refreshBtn) refreshBtn.style.display = "none";
      this.render();''')
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
