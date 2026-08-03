# ============================================================================
#  sefaz_gui.py  -  Tela para cadastrar empresas e rodar a exportacao SEFAZ
#
#  Gerencia o sefaz_config.json (empresas, pastas, periodo, certificado) e
#  dispara o sefaz_lote.py numa nova janela.
#
#  Rodar:  python sefaz_gui.py
# ============================================================================

import os
import sys
import json
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "sefaz_config.json")
LOTE_SCRIPT = os.path.join(BASE_DIR, "sefaz_lote.py")

CONFIG_PADRAO = {
    "pfx_path": "",
    "pfx_pass": "",
    "headless": False,
    "periodo_mes_anterior": True,
    "data_inicial": "",
    "data_final": "",
    "pasta_mes": "",
    "consultar": ["Emitidas", "Recebidas"],
    "empresas": [],
}


def carregar_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                cfg = json.load(f)
            for k, v in CONFIG_PADRAO.items():
                cfg.setdefault(k, v)
            return cfg
        except Exception:
            pass
    return dict(CONFIG_PADRAO)


class DialogoEmpresa(tk.Toplevel):
    """Janela para adicionar/editar uma empresa."""
    def __init__(self, master, empresa=None):
        super().__init__(master)
        self.title("Empresa")
        self.resultado = None
        self.resizable(False, False)
        self.grab_set()

        ie = (empresa or {}).get("ie", "")
        nome = (empresa or {}).get("nome", "")
        pasta = (empresa or {}).get("pasta", "")

        frm = ttk.Frame(self, padding=12)
        frm.grid()

        ttk.Label(frm, text="Inscrição Estadual:").grid(row=0, column=0, sticky="w", pady=4)
        self.e_ie = ttk.Entry(frm, width=30)
        self.e_ie.grid(row=0, column=1, columnspan=2, sticky="we", pady=4)
        self.e_ie.insert(0, ie)

        ttk.Label(frm, text="Nome (vai no arquivo):").grid(row=1, column=0, sticky="w", pady=4)
        self.e_nome = ttk.Entry(frm, width=30)
        self.e_nome.grid(row=1, column=1, columnspan=2, sticky="we", pady=4)
        self.e_nome.insert(0, nome)

        ttk.Label(frm, text="Pasta base da empresa:").grid(row=2, column=0, sticky="w", pady=4)
        self.e_pasta = ttk.Entry(frm, width=40)
        self.e_pasta.grid(row=2, column=1, sticky="we", pady=4)
        self.e_pasta.insert(0, pasta)
        ttk.Button(frm, text="Procurar…", command=self._escolher_pasta).grid(row=2, column=2, padx=4)

        btns = ttk.Frame(frm)
        btns.grid(row=3, column=0, columnspan=3, pady=(10, 0), sticky="e")
        ttk.Button(btns, text="Cancelar", command=self.destroy).grid(row=0, column=0, padx=4)
        ttk.Button(btns, text="OK", command=self._ok).grid(row=0, column=1)

        self.e_ie.focus()

    def _escolher_pasta(self):
        d = filedialog.askdirectory(title="Pasta de destino desta empresa")
        if d:
            d = d.replace("/", "\\")  # padrao Windows
            self.e_pasta.delete(0, tk.END)
            self.e_pasta.insert(0, d)

    def _ok(self):
        ie = self.e_ie.get().strip()
        nome = self.e_nome.get().strip()
        pasta = self.e_pasta.get().strip()
        if not ie or not nome or not pasta:
            messagebox.showwarning("Campos", "Preencha IE, nome e pasta.", parent=self)
            return
        self.resultado = {"ie": ie, "nome": nome, "pasta": pasta, "ativo": True}
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SEFAZ-MT — Exportação em lote")
        self.geometry("860x620")
        self.cfg = carregar_config()
        self._construir()
        self._preencher_tela()

    # ---------- construcao da interface ----------
    def _construir(self):
        pad = {"padx": 8, "pady": 4}

        # Certificado
        f_cert = ttk.LabelFrame(self, text="Certificado A1 (.pfx)")
        f_cert.pack(fill="x", **pad)
        ttk.Label(f_cert, text="Arquivo:").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        self.e_pfx = ttk.Entry(f_cert, width=60)
        self.e_pfx.grid(row=0, column=1, sticky="we", padx=6, pady=4)
        ttk.Button(f_cert, text="Procurar…", command=self._escolher_pfx).grid(row=0, column=2, padx=6)
        ttk.Label(f_cert, text="Senha:").grid(row=1, column=0, sticky="w", padx=6, pady=4)
        self.e_senha = ttk.Entry(f_cert, width=30, show="*")
        self.e_senha.grid(row=1, column=1, sticky="w", padx=6, pady=4)
        f_cert.columnconfigure(1, weight=1)

        # Periodo + opcoes
        f_opts = ttk.LabelFrame(self, text="Período e opções")
        f_opts.pack(fill="x", **pad)
        self.var_mes_ant = tk.BooleanVar()
        ttk.Checkbutton(f_opts, text="Usar mês anterior automaticamente",
                        variable=self.var_mes_ant, command=self._toggle_periodo).grid(
                        row=0, column=0, columnspan=4, sticky="w", padx=6, pady=4)
        ttk.Label(f_opts, text="Data inicial:").grid(row=1, column=0, sticky="w", padx=6)
        self.e_dini = ttk.Entry(f_opts, width=14)
        self.e_dini.grid(row=1, column=1, sticky="w", padx=6)
        ttk.Label(f_opts, text="Data final:").grid(row=1, column=2, sticky="w", padx=6)
        self.e_dfim = ttk.Entry(f_opts, width=14)
        self.e_dfim.grid(row=1, column=3, sticky="w", padx=6)
        ttk.Label(f_opts, text="Pasta do mês:").grid(row=1, column=4, sticky="w", padx=6)
        self.e_pmes = ttk.Entry(f_opts, width=12)
        self.e_pmes.grid(row=1, column=5, sticky="w", padx=6)
        ttk.Label(f_opts, text="(ex: 07.2026 — vazio = deriva do período)").grid(
            row=3, column=0, columnspan=6, sticky="w", padx=6, pady=(0, 4))

        self.var_emit = tk.BooleanVar()
        self.var_receb = tk.BooleanVar()
        ttk.Checkbutton(f_opts, text="Emitidas", variable=self.var_emit).grid(row=2, column=0, sticky="w", padx=6, pady=4)
        ttk.Checkbutton(f_opts, text="Recebidas", variable=self.var_receb).grid(row=2, column=1, sticky="w", padx=6, pady=4)
        self.var_headless = tk.BooleanVar()
        ttk.Checkbutton(f_opts, text="Rodar sem abrir janela (headless)",
                        variable=self.var_headless).grid(row=2, column=2, columnspan=2, sticky="w", padx=6, pady=4)

        # Empresas
        f_emp = ttk.LabelFrame(self, text="Empresas (marque as que quer consultar)")
        f_emp.pack(fill="both", expand=True, **pad)
        cols = ("sel", "ie", "nome", "pasta")
        self.tree = ttk.Treeview(f_emp, columns=cols, show="headings", height=10)
        self.tree.heading("sel", text="✓")
        self.tree.heading("ie", text="Inscrição Estadual")
        self.tree.heading("nome", text="Nome")
        self.tree.heading("pasta", text="Pasta de destino")
        self.tree.column("sel", width=36, anchor="center", stretch=False)
        self.tree.column("ie", width=140)
        self.tree.column("nome", width=180)
        self.tree.column("pasta", width=440)
        self.tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        sb = ttk.Scrollbar(f_emp, orient="vertical", command=self.tree.yview)
        sb.pack(side="left", fill="y", pady=6)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<Button-1>", self._toggle_ativo)
        self.tree.bind("<Double-1>", lambda e: self._editar())

        f_btn = ttk.Frame(f_emp)
        f_btn.pack(side="left", fill="y", padx=6, pady=6)
        ttk.Button(f_btn, text="Adicionar", command=self._adicionar).pack(fill="x", pady=2)
        ttk.Button(f_btn, text="Editar", command=self._editar).pack(fill="x", pady=2)
        ttk.Button(f_btn, text="Remover", command=self._remover).pack(fill="x", pady=2)
        ttk.Separator(f_btn, orient="horizontal").pack(fill="x", pady=6)
        ttk.Button(f_btn, text="Marcar todas", command=lambda: self._marcar_todas(True)).pack(fill="x", pady=2)
        ttk.Button(f_btn, text="Desmarcar todas", command=lambda: self._marcar_todas(False)).pack(fill="x", pady=2)

        # Acoes
        f_acao = ttk.Frame(self)
        f_acao.pack(fill="x", **pad)
        ttk.Button(f_acao, text="Salvar configuração", command=self._salvar).pack(side="left", padx=6)
        ttk.Button(f_acao, text="Rodar agora ▶", command=self._rodar).pack(side="right", padx=6)

    # ---------- helpers de estado ----------
    def _toggle_periodo(self):
        estado = "disabled" if self.var_mes_ant.get() else "normal"
        self.e_dini.configure(state=estado)
        self.e_dfim.configure(state=estado)

    def _escolher_pfx(self):
        f = filedialog.askopenfilename(title="Certificado A1",
                                       filetypes=[("Certificado", "*.pfx *.p12"), ("Todos", "*.*")])
        if f:
            self.e_pfx.delete(0, tk.END)
            self.e_pfx.insert(0, f.replace("/", "\\"))

    def _preencher_tela(self):
        c = self.cfg
        self.e_pfx.insert(0, c.get("pfx_path", ""))
        self.e_senha.insert(0, c.get("pfx_pass", ""))
        self.var_mes_ant.set(bool(c.get("periodo_mes_anterior", True)))
        self.e_dini.insert(0, c.get("data_inicial", ""))
        self.e_dfim.insert(0, c.get("data_final", ""))
        self.e_pmes.insert(0, c.get("pasta_mes", ""))
        self.var_emit.set("Emitidas" in c.get("consultar", []))
        self.var_receb.set("Recebidas" in c.get("consultar", []))
        self.var_headless.set(bool(c.get("headless", False)))
        self._toggle_periodo()
        self._recarregar_tree()

    def _recarregar_tree(self):
        self.tree.delete(*self.tree.get_children())
        for emp in self.cfg.get("empresas", []):
            marca = "☑" if emp.get("ativo", True) else "☐"
            self.tree.insert("", "end", values=(marca, emp["ie"], emp["nome"], emp["pasta"]))

    def _toggle_ativo(self, event):
        # Só alterna quando o clique for na coluna da caixinha (#1).
        if self.tree.identify_column(event.x) != "#1":
            return
        row = self.tree.identify_row(event.y)
        if not row:
            return
        idx = self.tree.index(row)
        emp = self.cfg["empresas"][idx]
        emp["ativo"] = not emp.get("ativo", True)
        self._recarregar_tree()
        return "break"  # nao seleciona a linha ao marcar

    def _marcar_todas(self, valor):
        for emp in self.cfg.get("empresas", []):
            emp["ativo"] = valor
        self._recarregar_tree()

    # ---------- CRUD empresas ----------
    def _adicionar(self):
        dlg = DialogoEmpresa(self)
        self.wait_window(dlg)
        if dlg.resultado:
            self.cfg["empresas"].append(dlg.resultado)
            self._recarregar_tree()

    def _editar(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Editar", "Selecione uma empresa.")
            return
        idx = self.tree.index(sel[0])
        dlg = DialogoEmpresa(self, self.cfg["empresas"][idx])
        self.wait_window(dlg)
        if dlg.resultado:
            dlg.resultado["ativo"] = self.cfg["empresas"][idx].get("ativo", True)
            self.cfg["empresas"][idx] = dlg.resultado
            self._recarregar_tree()

    def _remover(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Remover", "Selecione uma empresa.")
            return
        idx = self.tree.index(sel[0])
        nome = self.cfg["empresas"][idx]["nome"]
        if messagebox.askyesno("Remover", f"Remover '{nome}' da lista?"):
            del self.cfg["empresas"][idx]
            self._recarregar_tree()

    # ---------- salvar / rodar ----------
    def _coletar(self):
        consultar = []
        if self.var_emit.get():
            consultar.append("Emitidas")
        if self.var_receb.get():
            consultar.append("Recebidas")
        self.cfg["pfx_path"] = self.e_pfx.get().strip()
        self.cfg["pfx_pass"] = self.e_senha.get()
        self.cfg["headless"] = self.var_headless.get()
        self.cfg["periodo_mes_anterior"] = self.var_mes_ant.get()
        self.cfg["data_inicial"] = self.e_dini.get().strip()
        self.cfg["data_final"] = self.e_dfim.get().strip()
        self.cfg["pasta_mes"] = self.e_pmes.get().strip()
        self.cfg["consultar"] = consultar

    def _salvar(self, avisar=True):
        self._coletar()
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self.cfg, f, ensure_ascii=False, indent=2)
        if avisar:
            messagebox.showinfo("Salvo", "Configuração salva em sefaz_config.json")

    def _rodar(self):
        self._salvar(avisar=False)
        if not self.cfg["empresas"]:
            messagebox.showwarning("Aviso", "Adicione ao menos uma empresa.")
            return
        if not self.cfg["consultar"]:
            messagebox.showwarning("Aviso", "Marque Emitidas e/ou Recebidas.")
            return
        try:
            flags = subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0
            subprocess.Popen([sys.executable, LOTE_SCRIPT], cwd=BASE_DIR, creationflags=flags)
            messagebox.showinfo("Rodando", "A automação foi iniciada em uma nova janela.\n"
                                           "Acompanhe o progresso por lá.")
        except Exception as e:
            messagebox.showerror("Erro ao iniciar", str(e))


if __name__ == "__main__":
    App().mainloop()