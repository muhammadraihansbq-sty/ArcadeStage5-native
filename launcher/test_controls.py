import launcher, traceback
app = launcher.App()
def open_it():
    try:
        app.open_controls()
        print("opened")
    except Exception:
        traceback.print_exc()
def dump():
    for w in app.winfo_children():
        print(type(w).__name__, getattr(w, "title", lambda: "")())
    app.destroy()
app.after(300, open_it)
app.after(2000, dump)
app.mainloop()
