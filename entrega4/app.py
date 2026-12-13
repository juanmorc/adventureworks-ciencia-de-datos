"""Interfaz local para ejecutar y presentar el ETL."""

import tkinter as tk
from queue import Empty, Queue
from threading import Thread
from tkinter import ttk

from etl import DEMO_SCHEMA, SCHEMA, describe, error_message, run, run_sql_login
from muestra import load_example


def odbc_value(value):
    return "{" + value.replace("}", "}}") + "}"


def launch():
    window = tk.Tk()
    window.title("AdventureWorks · ETL de ventas")
    window.geometry("1020x700")
    window.minsize(890, 650)
    window.configure(background="#e9eff4")

    style = ttk.Style(window)
    style.theme_use("clam")
    style.configure("TFrame", background="#e9eff4")
    style.configure("TLabel", background="#e9eff4", foreground="#142e44", font=("Segoe UI", 10))
    style.configure("Title.TLabel", font=("Segoe UI Semibold", 26))
    style.configure("Sub.TLabel", font=("Segoe UI", 11))
    style.configure("TLabelframe", background="#e9eff4")
    style.configure("TLabelframe.Label", background="#e9eff4", foreground="#142e44",
                    font=("Segoe UI Semibold", 11))
    style.configure("Run.TButton", font=("Segoe UI Semibold", 11), foreground="white",
                    background="#0c6f69", padding=(13, 7))
    style.map("Run.TButton", background=[("active", "#105752"), ("disabled", "#607776")])

    body = ttk.Frame(window, padding=(28, 22))
    body.pack(fill="both", expand=True)
    body.columnconfigure((0, 1), weight=1, uniform="connections")
    body.rowconfigure(5, weight=1)
    ttk.Label(body, text="AdventureWorks", style="Title.TLabel").grid(row=0, columnspan=2, sticky="w")
    ttk.Label(body, text="ETL de ventas por Internet y por revendedores", style="Sub.TLabel").grid(
        row=1, columnspan=2, sticky="w", pady=(0, 17))

    source = ttk.LabelFrame(body, text="Origen · SQL Server", padding=11)
    target = ttk.LabelFrame(body, text="Destino · PostgreSQL", padding=11)
    source.grid(row=2, column=0, sticky="nsew", padx=(0, 8))
    target.grid(row=2, column=1, sticky="nsew", padx=(8, 0))
    source.columnconfigure(1, weight=1)
    target.columnconfigure(1, weight=1)

    def entry(parent, row, label, default="", secret=False):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=3)
        value = tk.StringVar(value=default)
        ttk.Entry(parent, textvariable=value, show="•" if secret else "").grid(
            row=row, column=1, sticky="ew", pady=3)
        return value

    sql_server = entry(source, 0, "Servidor", "localhost,1433")
    sql_database = entry(source, 1, "Base de datos", "AdventureWorks2022")
    sql_driver = entry(source, 2, "ODBC para auth. Windows", "ODBC Driver 18 for SQL Server")
    sql_user = entry(source, 3, "Usuario (vacío = Windows)")
    sql_password = entry(source, 4, "Contraseña", secret=True)
    trust_local = tk.BooleanVar()
    ttk.Checkbutton(source, text="ODBC: confiar en el certificado local", variable=trust_local).grid(
        row=5, columnspan=2, sticky="w", pady=(3, 0))

    pg_host = entry(target, 0, "Servidor", "localhost")
    pg_port = entry(target, 1, "Puerto", "5432")
    pg_database = entry(target, 2, "Base de datos", "postgres")
    pg_user = entry(target, 3, "Usuario", "postgres")
    pg_password = entry(target, 4, "Contraseña", secret=True)
    ttk.Label(target, text=f"Esquema: {SCHEMA}").grid(row=5, columnspan=2, sticky="w", pady=(3, 0))

    actions = ttk.Frame(body)
    actions.grid(row=3, columnspan=2, sticky="ew", pady=(14, 7))
    status = tk.StringVar(value="Listo")
    ttk.Label(actions, textvariable=status, style="Sub.TLabel").pack(side="right")
    ttk.Label(body, text="Resultado de la ejecución", style="Sub.TLabel").grid(
        row=4, columnspan=2, sticky="w", pady=(0, 5))

    log = tk.Text(body, height=8, wrap="word", state="disabled", bg="#fbfdff", fg="#142e44",
                  font=("Segoe UI", 11), padx=13, pady=10, relief="flat")
    log.grid(row=5, columnspan=2, sticky="nsew")
    ttk.Label(body, text="Power BI · PostgreSQL · ventas_powerbi y conciliacion_powerbi").grid(
        row=6, columnspan=2, sticky="w", pady=(8, 0))

    events = Queue()

    def append(message):
        log.configure(state="normal")
        log.insert("end", message + "\n")
        log.see("end")
        log.configure(state="disabled")

    def start(demo):
        try:
            port = int(pg_port.get())
            if not 1 <= port <= 65535:
                raise ValueError("El puerto de PostgreSQL debe estar entre 1 y 65535.")
        except ValueError:
            append("Introduce un puerto de PostgreSQL válido (1–65535).")
            return
        pg = dict(host=pg_host.get().strip(), port=port, dbname=pg_database.get().strip(),
                  user=pg_user.get().strip(), password=pg_password.get())
        if not all(pg[field] for field in ("host", "dbname", "user")):
            append("Completa el servidor, la base de datos y el usuario de PostgreSQL.")
            return

        server, database, driver = (field.get().strip() for field in (sql_server, sql_database, sql_driver))
        user, password = sql_user.get().strip(), sql_password.get()
        if not demo and not (server and database and (user or driver)):
            append("Completa el servidor y la base de datos, con un usuario SQL o un controlador ODBC.")
            return
        trust = "yes" if trust_local.get() else "no"
        source_dsn = (
            f"DRIVER={odbc_value(driver)};SERVER={odbc_value(server)};"
            f"DATABASE={odbc_value(database)};Encrypt=yes;TrustServerCertificate={trust};"
        )
        source_dsn += "Trusted_Connection=yes;"

        log.configure(state="normal")
        log.delete("1.0", "end")
        log.configure(state="disabled")
        status.set("En ejecución…")
        for button in (run_button, demo_button):
            button.state(["disabled"])

        def progress(message):
            events.put(("log", message))

        def work():
            try:
                if demo:
                    summary = load_example("", progress, **pg)
                elif user:
                    summary = run_sql_login(server, database, user, password, "", progress, **pg)
                else:
                    summary = run(source_dsn, "", progress, **pg)
                describe(summary, progress)
                progress(f"Carga confirmada en {DEMO_SCHEMA if demo else SCHEMA}.")
                events.put(("done", "Carga completada"))
            except Exception as error:
                progress(error_message(error))
                events.put(("done", "Error de ejecución"))

        Thread(target=work, daemon=False).start()

    def poll():
        try:
            while True:
                kind, message = events.get_nowait()
                if kind == "log":
                    append(message)
                else:
                    status.set(message)
                    for button in (run_button, demo_button):
                        button.state(["!disabled"])
        except Empty:
            window.after(100, poll)

    run_button = ttk.Button(actions, text="Ejecutar ETL", style="Run.TButton", command=lambda: start(False))
    run_button.pack(side="left", padx=(0, 8))
    demo_button = ttk.Button(actions, text="Cargar ejemplo en PostgreSQL", command=lambda: start(True))
    demo_button.pack(side="left")
    window.after(100, poll)
    window.mainloop()


if __name__ == "__main__":
    launch()
