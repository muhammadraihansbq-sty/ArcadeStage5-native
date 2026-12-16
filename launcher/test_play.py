import launcher
app = launcher.App()
app.cfg["game_dir"] = r"F:\InitialD5-Port\original"
app.cfg["work_dir"] = r"C:\Users\admin\AppData\Local\AS5Launcher\work"
seen = {}
class FakeProc:
    def wait(self): return 0
def fake_popen(cmd, cwd=None):
    seen["cmd"] = cmd; seen["cwd"] = cwd
    return FakeProc()
launcher.subprocess.Popen = fake_popen
app.verified = True
app.play(test_mode=False)
print("CMD:", seen.get("cmd"))
print("CWD:", seen.get("cwd"))
app.update()
app.destroy()
