import launcher
app = launcher.App()
app.after(300, app._on_main)
app.mainloop()
