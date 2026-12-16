import shutil, tempfile, pathlib
import launcher
src = pathlib.Path(r"F:\InitialD5-Port\linuxloader\controls.ini")
tmp = pathlib.Path(tempfile.gettempdir()) / "controls_test.ini"
shutil.copyfile(src, tmp)
print("before:", launcher.first_token(launcher.get_ini_value(tmp, "Common", "P1_Start")))
print("set:", launcher.set_ini_key(tmp, "Common", "P1_Start", "KEY_KP_Enter"))
print("after :", launcher.first_token(launcher.get_ini_value(tmp, "Common", "P1_Start")))
print("full  :", launcher.get_ini_value(tmp, "Common", "P1_Start"))
print("keysym:", launcher.keysym_to_token("Return"), launcher.keysym_to_token("F7"), launcher.keysym_to_token("a"))
print("label :", launcher.token_label("KEY_KP_Enter"), launcher.token_label("KEY_Left"))
tmp.unlink()
