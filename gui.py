"""
VinoManager — Pannello di Controllo
====================================
Interfaccia grafica per gestire il sistema senza competenze tecniche.

Requisiti: Python 3.10+ (già incluso con Windows)
Avvio:     doppio click su questo file, oppure: python pannello.py

L'applicazione deve trovarsi nella cartella radice del progetto
(dove si trova docker-compose.prod.yml).
"""

import subprocess
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from pathlib import Path
from datetime import datetime
import os
import sys

# ─── Configurazione ──────────────────────────────────────────────────────────

# Se eseguito come .exe, usa la cartella da cui è stato lanciato
# Se eseguito come .py, usa la cartella del file
if getattr(sys, 'frozen', False):
    PROJECT_DIR = Path(os.getcwd())
else:
    PROJECT_DIR = Path(__file__).resolve().parent
COMPOSE_CMD = [
    "docker", "compose",
    "-f", "docker-compose.prod.yml",
    "--env-file", ".env.prod",
]
TAILSCALE_SERVE_CMD = "tailscale serve --bg --https=8445 http://127.0.0.1:8090"

# ─── Colori design system ────────────────────────────────────────────────────

BG           = "#faf8f5"
BG_CARD      = "#ffffff"
BG_SIDEBAR   = "#2f2019"
FG_DARK      = "#2f2019"
FG_MID       = "#583f31"
FG_LIGHT     = "#a08a73"
WINE         = "#ab2049"
WINE_HOVER   = "#8a1a3b"
OLIVE        = "#566124"
OLIVE_HOVER  = "#455018"
AMBER        = "#d97706"
BARK_LIGHT   = "#ded3bb"
SUCCESS_BG   = "#e8f5e9"
ERROR_BG     = "#fce4ec"
BORDER       = "#e8e0d0"


class VinoManagerHMI:
    def __init__(self, root):
        self.root = root
        self.root.title("VinoManager — Pannello di Controllo")
        self.root.geometry("820x650")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        self.root.minsize(700, 500)

        # Icona (se disponibile)
        try:
            self.root.iconbitmap(default="")
        except Exception:
            pass

        self._build_ui()
        self._refresh_status()

    # ─── UI ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg=BG_SIDEBAR, height=56)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text="🍷  VinoManager — Pannello di Controllo",
            font=("Segoe UI", 15, "bold"), fg="white", bg=BG_SIDEBAR,
        ).pack(side="left", padx=16, pady=12)

        tk.Label(
            header, text=f"Cartella: {PROJECT_DIR}",
            font=("Segoe UI", 9), fg=FG_LIGHT, bg=BG_SIDEBAR,
        ).pack(side="right", padx=16)

        # Main container
        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True, padx=16, pady=12)

        # ── Riga pulsanti ────────────────────────────────────────────────
        btn_frame = tk.Frame(main, bg=BG)
        btn_frame.pack(fill="x", pady=(0, 12))

        buttons = [
            ("🔄  Aggiorna Codice\n(git pull)", OLIVE, OLIVE_HOVER, self._action_git_pull),
            ("🔨  Rebuild & Avvia\nContainer", WINE, WINE_HOVER, self._action_rebuild),
            ("🔁  Riavvia\nTailscale", FG_MID, BG_SIDEBAR, self._action_tailscale),
            ("📊  Aggiorna\nStato", "#2563eb", "#1d4ed8", self._action_refresh),
        ]

        for text, bg_color, hover_color, cmd in buttons:
            btn = tk.Button(
                btn_frame, text=text, font=("Segoe UI", 10, "bold"),
                fg="white", bg=bg_color, activebackground=hover_color,
                activeforeground="white", relief="flat", cursor="hand2",
                bd=0, padx=18, pady=10, command=cmd,
            )
            btn.pack(side="left", expand=True, fill="x", padx=4)
            # Hover effect
            btn.bind("<Enter>", lambda e, b=btn, c=hover_color: b.config(bg=c))
            btn.bind("<Leave>", lambda e, b=btn, c=bg_color: b.config(bg=c))

        # ── Stato container ──────────────────────────────────────────────
        status_frame = tk.LabelFrame(
            main, text="  Stato Container  ",
            font=("Segoe UI", 11, "bold"), fg=FG_DARK, bg=BG_CARD,
            bd=1, relief="solid", padx=12, pady=8,
        )
        status_frame.pack(fill="x", pady=(0, 12))
        status_frame.configure(highlightbackground=BORDER, highlightthickness=1)

        # Treeview per container
        columns = ("container", "immagine", "stato", "porte")
        self.tree = ttk.Treeview(
            status_frame, columns=columns, show="headings", height=7,
        )
        self.tree.heading("container", text="Container")
        self.tree.heading("immagine", text="Immagine")
        self.tree.heading("stato", text="Stato")
        self.tree.heading("porte", text="Porte")

        self.tree.column("container", width=200, anchor="w")
        self.tree.column("immagine", width=200, anchor="w")
        self.tree.column("stato", width=180, anchor="w")
        self.tree.column("porte", width=180, anchor="w")

        # Style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
            font=("Segoe UI", 10),
            rowheight=26,
            background=BG_CARD,
            fieldbackground=BG_CARD,
            foreground=FG_DARK,
        )
        style.configure("Treeview.Heading",
            font=("Segoe UI", 10, "bold"),
            background=BARK_LIGHT,
            foreground=FG_DARK,
        )
        style.map("Treeview", background=[("selected", "#e8d5c4")])

        self.tree.pack(fill="x")

        # Timestamp
        self.lbl_last_update = tk.Label(
            status_frame, text="", font=("Segoe UI", 8), fg=FG_LIGHT, bg=BG_CARD,
        )
        self.lbl_last_update.pack(anchor="e", pady=(4, 0))

        # ── Log output ───────────────────────────────────────────────────
        log_frame = tk.LabelFrame(
            main, text="  Log Operazioni  ",
            font=("Segoe UI", 11, "bold"), fg=FG_DARK, bg=BG_CARD,
            bd=1, relief="solid", padx=12, pady=8,
        )
        log_frame.pack(fill="both", expand=True)
        log_frame.configure(highlightbackground=BORDER, highlightthickness=1)

        self.log = scrolledtext.ScrolledText(
            log_frame, height=10, font=("Consolas", 10),
            bg="#1e1e1e", fg="#d4d4d4", insertbackground="#d4d4d4",
            relief="flat", wrap="word", state="disabled",
        )
        self.log.pack(fill="both", expand=True)

        # Tag per colorare output
        self.log.tag_config("success", foreground="#4ec56a")
        self.log.tag_config("error", foreground="#f44747")
        self.log.tag_config("info", foreground="#569cd6")
        self.log.tag_config("warn", foreground="#dcdcaa")
        self.log.tag_config("header", foreground="#c586c0", font=("Consolas", 10, "bold"))

        # Footer
        footer = tk.Frame(self.root, bg=BARK_LIGHT, height=28)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(
            footer, text="VinoManager © 2026 — Pannello di Controllo",
            font=("Segoe UI", 8), fg=FG_MID, bg=BARK_LIGHT,
        ).pack(pady=5)

    # ─── Logging ─────────────────────────────────────────────────────────

    def _log(self, msg, tag=None):
        self.log.config(state="normal")
        if tag:
            self.log.insert("end", msg + "\n", tag)
        else:
            self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def _log_header(self, title):
        ts = datetime.now().strftime("%H:%M:%S")
        self._log(f"\n{'─' * 60}", "info")
        self._log(f"  [{ts}] {title}", "header")
        self._log(f"{'─' * 60}", "info")

    # ─── Esecuzione comandi ──────────────────────────────────────────────

    def _run_in_thread(self, func):
        """Esegue una funzione in un thread separato per non bloccare la UI."""
        thread = threading.Thread(target=func, daemon=True)
        thread.start()

    def _run_cmd(self, cmd, label, cwd=None, shell=False):
        """Esegue un comando e logga output in tempo reale."""
        self._log_header(label)
        self._log(f"$ {cmd if isinstance(cmd, str) else ' '.join(cmd)}", "info")

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=cwd or str(PROJECT_DIR),
                shell=shell,
                encoding="utf-8",
                errors="replace",
            )

            for line in process.stdout:
                line = line.rstrip()
                if line:
                    # Colora in base al contenuto
                    if "error" in line.lower() or "failed" in line.lower():
                        self._log(f"  {line}", "error")
                    elif "warning" in line.lower():
                        self._log(f"  {line}", "warn")
                    elif "success" in line.lower() or "done" in line.lower() or "✓" in line:
                        self._log(f"  {line}", "success")
                    else:
                        self._log(f"  {line}")

            process.wait()

            if process.returncode == 0:
                self._log(f"\n✓ {label} completato con successo", "success")
            else:
                self._log(f"\n✗ {label} terminato con errore (code {process.returncode})", "error")

            return process.returncode == 0

        except FileNotFoundError:
            self._log(f"\n✗ Comando non trovato: {cmd[0] if isinstance(cmd, list) else cmd}", "error")
            self._log("  Verifica che Docker Desktop e/o Tailscale siano installati.", "warn")
            return False
        except Exception as e:
            self._log(f"\n✗ Errore imprevisto: {e}", "error")
            return False

    # ─── Azioni ──────────────────────────────────────────────────────────

    def _action_git_pull(self):
        self._run_in_thread(self._do_git_pull)

    def _do_git_pull(self):
        self._run_cmd(
            ["git", "pull", "--ff-only"],
            "Aggiornamento codice (git pull)",
        )
        # Fix automatico CRLF su entrypoint.sh
        entrypoint = PROJECT_DIR / "backend" / "entrypoint.sh"
        if entrypoint.exists():
            self._log("\n  Fix automatico fine riga entrypoint.sh...", "info")
            try:
                content = entrypoint.read_bytes()
                fixed = content.replace(b"\r\n", b"\n")
                if content != fixed:
                    entrypoint.write_bytes(fixed)
                    self._log("  ✓ Convertito CRLF → LF", "success")
                else:
                    self._log("  ✓ Già in formato LF", "success")
            except Exception as e:
                self._log(f"  ✗ Errore fix CRLF: {e}", "error")

    def _action_rebuild(self):
        if not messagebox.askyesno(
            "Conferma Rebuild",
            "Vuoi rebuilddare e riavviare tutti i container?\n\n"
            "Il gestionale sarà temporaneamente non disponibile\n"
            "durante il processo (1-3 minuti).",
        ):
            return
        self._run_in_thread(self._do_rebuild)

    def _do_rebuild(self):
        # Fix entrypoint prima del build
        entrypoint = PROJECT_DIR / "backend" / "entrypoint.sh"
        if entrypoint.exists():
            content = entrypoint.read_bytes()
            fixed = content.replace(b"\r\n", b"\n")
            if content != fixed:
                entrypoint.write_bytes(fixed)
                self._log("Fix automatico CRLF → LF su entrypoint.sh", "info")

        # Step 1: ferma e rimuovi container
        self._run_cmd(
            [*COMPOSE_CMD, "down"],
            "Stop container (down)",
        )

        # Step 2: rebuild e avvia
        success = self._run_cmd(
            [*COMPOSE_CMD, "up", "-d", "--build"],
            "Rebuild & avvio container",
        )
        if success:
            self.root.after(5000, self._refresh_status)

    def _action_tailscale(self):
        self._run_in_thread(self._do_tailscale)

    def _do_tailscale(self):
        # Step 1: reset
        self._run_cmd(
            ["tailscale", "serve", "reset"],
            "Tailscale serve reset",
            shell=False,
        )
        # Step 2: riavvia
        self._run_cmd(
            TAILSCALE_SERVE_CMD.split(),
            "Tailscale serve riavvio",
            shell=False,
        )
        # Step 3: verifica
        self._run_cmd(
            ["tailscale", "serve", "status"],
            "Tailscale serve status",
            shell=False,
        )

    def _action_refresh(self):
        self._run_in_thread(self._refresh_status)

    def _refresh_status(self):
        """Aggiorna la tabella stato container."""
        try:
            result = subprocess.run(
                ["docker", "ps",
                 "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"],
                capture_output=True, text=True, timeout=10,
                cwd=str(PROJECT_DIR),
            )

            # Pulisci treeview
            self.root.after(0, self._update_tree, result.stdout.strip())

        except FileNotFoundError:
            self.root.after(0, self._update_tree_error, "Docker non trovato")
        except subprocess.TimeoutExpired:
            self.root.after(0, self._update_tree_error, "Timeout")
        except Exception as e:
            self.root.after(0, self._update_tree_error, str(e))

    def _update_tree(self, output):
        for item in self.tree.get_children():
            self.tree.delete(item)

        if not output:
            self.tree.insert("", "end", values=("Nessun container", "", "", ""))
            return

        for line in output.split("\n"):
            parts = line.split("\t")
            if len(parts) >= 4:
                name, image, status, ports = parts[0], parts[1], parts[2], parts[3]
                # Filtra solo container wine-manager
                if "wine-manager" in name.lower():
                    # Abbrevia porte per leggibilità
                    ports_short = ports.replace("0.0.0.0:", "").replace(", ", "\n") if ports else "—"
                    self.tree.insert("", "end", values=(name, image, status, ports_short))

        ts = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        self.lbl_last_update.config(text=f"Ultimo aggiornamento: {ts}")

    def _update_tree_error(self, msg):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.tree.insert("", "end", values=(f"Errore: {msg}", "", "", ""))


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    # Verifica che siamo nella cartella giusta
    if not (PROJECT_DIR / "docker-compose.prod.yml").exists():
        messagebox.showerror(
            "Cartella non valida",
            f"Il file 'docker-compose.prod.yml' non è stato trovato in:\n\n"
            f"{PROJECT_DIR}\n\n"
            "Sposta questo file nella cartella radice del progetto wine-manager.",
        )
        sys.exit(1)

    root = tk.Tk()
    app = VinoManagerHMI(root)
    root.mainloop()


if __name__ == "__main__":
    main()