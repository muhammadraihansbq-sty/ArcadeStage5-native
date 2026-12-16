import launcher
app = launcher.App()
def dump():
    print("verified=", app.verified, "verifying=", app._verifying)
    print("headline=", app.headline_var.get())
    print("subhead=", app.subhead_var.get())
    print("status=", app.status.msg_var.get(), "|", app.status.detail_var.get())
    print("hash=", app.hash_display.hash_value)
    print("tacho=", app.tacho.value, "target=", app.tacho.target)
    print("btn=", app.main_btn.itemcget(app.main_btn.label, "text"))
    app.destroy()
app.after(400, app._on_main)
app.after(6000, dump)
app.mainloop()
