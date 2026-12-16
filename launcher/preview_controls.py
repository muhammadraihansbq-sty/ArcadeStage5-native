import launcher
app = launcher.App()
app.after(400, app.open_controls)
app.mainloop()
