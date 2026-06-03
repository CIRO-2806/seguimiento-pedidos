import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta

from model.constants import AZUL, AZUL_HEADER
from model.data_manager import cargar_turnos_api, cargar_config, guardar_config, formatear_fecha_relativa, _diagnostico_api, descubrir_organizacion


class VentanaTurnosCalendly:
    def __init__(self, padre):
        self.ventana = tk.Toplevel(padre)
        self.ventana.title("Grupo Multi - Turnos Calendly")
        self.ventana.configure(bg="#ffffff")
        self.ventana.state("zoomed")
        self.ventana.minsize(900, 500)

        barra = tk.Frame(self.ventana, bg=AZUL)
        barra.pack(fill=tk.X)
        tk.Label(barra, text="Grupo Multi - Turnos Programados (Calendly)",
                 font=("Segoe UI", 20, "bold"),
                 bg=AZUL, fg="#ffffff", padx=20, pady=10).pack()

        frame_filtro = tk.Frame(self.ventana, bg="#ffffff")
        frame_filtro.pack(fill=tk.X, padx=25, pady=(15, 10))

        tk.Label(frame_filtro, text="Filtrar:",
                 font=("Segoe UI", 13),
                 bg="#ffffff", fg="#555").pack(side=tk.LEFT, padx=(0, 8))

        self.filtro_var = tk.StringVar(value="todos")
        filtros = [("Hoy", "hoy"), ("Mañana", "manana"), ("Esta Semana", "semana"),
                   ("Este Mes", "mes"), ("Todos", "todos")]
        for texto, val in filtros:
            tk.Radiobutton(frame_filtro, text=texto, variable=self.filtro_var, value=val,
                           font=("Segoe UI", 13), bg="#ffffff", fg="#555",
                           activebackground="#ffffff", activeforeground="#555",
                           selectcolor="#ffffff", cursor="hand2",
                           command=self.filtrar).pack(side=tk.LEFT, padx=(0, 10))

        lbl_cant = tk.Label(frame_filtro, text="Turnos:",
                            font=("Segoe UI", 13),
                            bg="#ffffff", fg="#555")
        lbl_cant.pack(side=tk.LEFT, padx=(15, 5))
        self.label_cantidad = tk.Label(frame_filtro, text="0",
                                       font=("Segoe UI", 13, "bold"),
                                       bg="#ffffff", fg=AZUL)
        self.label_cantidad.pack(side=tk.LEFT)

        btn_diag = tk.Button(frame_filtro, text="Diagnóstico",
                             font=("Segoe UI", 13, "bold"),
                             bg="#e67e22", fg="#ffffff",
                             activebackground="#d35400",
                             activeforeground="#ffffff",
                             relief=tk.FLAT, bd=0, cursor="hand2",
                             padx=20, command=self.diagnosticar)
        btn_diag.pack(side=tk.RIGHT, padx=(8, 0), ipady=2)

        btn_recargar = tk.Button(frame_filtro, text="Recargar",
                                 font=("Segoe UI", 13, "bold"),
                                 bg=AZUL, fg="#ffffff",
                                 activebackground=AZUL_HEADER,
                                 activeforeground="#ffffff",
                                 relief=tk.FLAT, bd=0, cursor="hand2",
                                 padx=20, command=self.cargar_datos)
        btn_recargar.pack(side=tk.RIGHT, padx=(8, 0), ipady=2)

        btn_config = tk.Button(frame_filtro, text="Configurar API",
                               font=("Segoe UI", 13, "bold"),
                               bg="#27ae60", fg="#ffffff",
                               activebackground="#219a52",
                               activeforeground="#ffffff",
                               relief=tk.FLAT, bd=0, cursor="hand2",
                               padx=20, command=self.configurar_api)
        btn_config.pack(side=tk.RIGHT, padx=(8, 0), ipady=2)

        self.label_api_status = tk.Label(frame_filtro, text="",
                                         font=("Segoe UI", 12),
                                         bg="#ffffff", fg="#888")
        self.label_api_status.pack(side=tk.RIGHT, padx=(8, 0))

        frame_tabla = tk.Frame(self.ventana, bg="#ffffff")
        frame_tabla.pack(fill=tk.BOTH, expand=True, padx=25, pady=(0, 15))

        columnas = ("fecha", "hora", "hora_fin", "nombre", "pedido", "tipo",
                    "patente", "asesor", "telefono")
        self.tabla = ttk.Treeview(frame_tabla, columns=columnas, show="headings",
                                  selectmode="browse")

        estilo = ttk.Style()
        estilo.configure("Treeview",
                         font=("Segoe UI", 13),
                         rowheight=36,
                         background="#ffffff",
                         foreground=AZUL,
                         fieldbackground="#ffffff",
                         borderwidth=0)
        estilo.configure("Treeview.Heading",
                         font=("Segoe UI", 13, "bold"),
                         background=AZUL_HEADER,
                         foreground="#ffffff",
                         borderwidth=0)
        self.tabla.configure(style="Treeview")

        self.tabla.heading("fecha", text="Fecha")
        self.tabla.heading("hora", text="Desde")
        self.tabla.heading("hora_fin", text="Hasta")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("pedido", text="Pedido")
        self.tabla.heading("tipo", text="Tipo")
        self.tabla.heading("patente", text="Patente / Vehículo")
        self.tabla.heading("asesor", text="Asesor")
        self.tabla.heading("telefono", text="Teléfono")

        self.tabla.column("fecha", width=110, anchor="center")
        self.tabla.column("hora", width=80, anchor="center")
        self.tabla.column("hora_fin", width=80, anchor="center")
        self.tabla.column("nombre", width=220, anchor="w")
        self.tabla.column("pedido", width=200, anchor="w")
        self.tabla.column("tipo", width=180, anchor="w")
        self.tabla.column("patente", width=180, anchor="w")
        self.tabla.column("asesor", width=160, anchor="w")
        self.tabla.column("telefono", width=140, anchor="w")

        self.tabla.tag_configure("hoy", background="#e8f5e9")
        self.tabla.tag_configure("futuro", background="#e3f2fd")
        self.tabla.tag_configure("pasado", foreground="#aaaaaa")

        self.tabla.bind("<Double-1>", self._mostrar_detalle)

        scroll_y = tk.Scrollbar(frame_tabla, orient=tk.VERTICAL, command=self.tabla.yview)
        scroll_x = tk.Scrollbar(frame_tabla, orient=tk.HORIZONTAL, command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tabla.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        self.tabla.bind("<MouseWheel>", self._scroll_y)
        self.tabla.bind("<Shift-MouseWheel>", self._scroll_x)
        frame_tabla.bind("<MouseWheel>", self._scroll_y)
        frame_tabla.bind("<Shift-MouseWheel>", self._scroll_x)

        self.turnos = []
        self.cargar_datos()

    def configurar_api(self):
        config = cargar_config()

        w = tk.Toplevel(self.ventana)
        w.title("Configurar API de Calendly")
        w.configure(bg="#ffffff")
        w.geometry("650x350")
        w.resizable(False, False)
        w.grab_set()

        main = tk.Frame(w, bg="#ffffff")
        main.pack(fill=tk.BOTH, expand=True, padx=25, pady=20)

        tk.Label(main, text="Configuración API Calendly",
                 font=("Segoe UI", 18, "bold"),
                 bg="#ffffff", fg=AZUL).pack(pady=(0, 15))

        tk.Label(main, text="Token de API:",
                 font=("Segoe UI", 13),
                 bg="#ffffff", fg="#555", anchor="w").pack(fill=tk.X)
        entry_token = tk.Entry(main, font=("Segoe UI", 12),
                               bg="#ffffff", fg=AZUL,
                               insertbackground=AZUL,
                               relief=tk.SOLID, bd=2)
        entry_token.pack(fill=tk.X, pady=(2, 8), ipady=4)
        entry_token.insert(0, config.get("calendly_token", ""))

        tk.Label(main, text="Organization URI:",
                 font=("Segoe UI", 13),
                 bg="#ffffff", fg="#555", anchor="w").pack(fill=tk.X)
        frame_org = tk.Frame(main, bg="#ffffff")
        frame_org.pack(fill=tk.X, pady=(2, 12))
        entry_org = tk.Entry(frame_org, font=("Segoe UI", 12),
                             bg="#ffffff", fg=AZUL,
                             insertbackground=AZUL,
                             relief=tk.SOLID, bd=2)
        entry_org.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)
        entry_org.insert(0, config.get("calendly_org_uri", ""))

        def descubrir():
            tok = entry_token.get().strip()
            if not tok:
                messagebox.showwarning("Faltan datos", "Primero ingres\u00e1 el Token de API.")
                return
            resultado = descubrir_organizacion(tok)
            if resultado and resultado.startswith("https://"):
                entry_org.delete(0, tk.END)
                entry_org.insert(0, resultado)
                messagebox.showinfo("Descubierto",
                                    "Organization URI obtenida autom\u00e1ticamente.")
            elif resultado is None:
                messagebox.showerror("Error", "Token vac\u00edo.")
            else:
                messagebox.showerror("Error API",
                                     f"No se pudo obtener la Organization URI:\n\n{resultado}\n\n"
                                     "El token podr\u00eda ser inv\u00e1lido o haber expirado.\n"
                                     "Gener\u00e1 uno nuevo en: Calendly > Integrations > API Webhooks")

        tk.Button(frame_org, text="Descubrir",
                  font=("Segoe UI", 12, "bold"),
                  bg="#27ae60", fg="#ffffff",
                  activebackground="#219a52",
                  activeforeground="#ffffff",
                  relief=tk.FLAT, bd=0, cursor="hand2",
                  padx=12, command=descubrir).pack(side=tk.RIGHT, padx=(6, 0), ipady=2)

        def guardar():
            token = entry_token.get().strip()
            org = entry_org.get().strip()
            if not token or not org:
                messagebox.showwarning("Faltan datos",
                                       "Complet\u00e1 ambos campos.")
                return
            guardar_config({"calendly_token": token, "calendly_org_uri": org})
            messagebox.showinfo("Configuraci\u00f3n",
                                "Configuraci\u00f3n guardada.")
            w.destroy()
            self.cargar_datos()

        tk.Button(main, text="Guardar",
                  font=("Segoe UI", 15, "bold"),
                  bg=AZUL, fg="#ffffff",
                  activebackground=AZUL_HEADER,
                  activeforeground="#ffffff",
                  relief=tk.FLAT, bd=0, cursor="hand2",
                  command=guardar).pack(fill=tk.X, ipady=5)

        tk.Button(main, text="Cancelar",
                  font=("Segoe UI", 14),
                  bg="#e0e0e0", fg="#666",
                  activebackground="#cccccc",
                  activeforeground="#333",
                  relief=tk.FLAT, bd=0, cursor="hand2",
                  command=w.destroy).pack(fill=tk.X, pady=(6, 0), ipady=4)

    def _scroll_y(self, e):
        self.tabla.yview_scroll(-(e.delta // 15), "units")

    def diagnosticar(self):
        r = _diagnostico_api()
        messagebox.showinfo("Diagnóstico API", r["mensaje"])

    def _scroll_x(self, e):
        self.tabla.yview_scroll(-(e.delta // 15), "units")

    def cargar_datos(self):
        api_turnos = cargar_turnos_api()

        config = cargar_config()
        if api_turnos is None:
            if config.get("calendly_token"):
                self.label_api_status.config(text="Error de API (revis\u00e1 token/permisos)", fg="#e74c3c")
            else:
                self.label_api_status.config(text="API no configurada", fg="#f39c12")
            self.turnos = []
        else:
            self.label_api_status.config(
                text=f"API: {len(api_turnos)} turnos" if api_turnos else "API: sin turnos",
                fg="#27ae60" if api_turnos else "#f39c12")
            self.turnos = api_turnos
        self.filtrar()

    def filtrar(self, event=None):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        hoy = date.today()
        filtro = self.filtro_var.get()

        filtrados = []
        for t in self.turnos:
            if not t["datetime"]:
                if filtro != "todos":
                    continue
                tag = "pasado"
            else:
                d = t["datetime"].date()
                if filtro == "hoy" and d != hoy:
                    continue
                elif filtro == "manana" and d != hoy + timedelta(days=1):
                    continue
                elif filtro == "semana":
                    if d < hoy or d > hoy + timedelta(days=6):
                        continue
                elif filtro == "mes":
                    if d < hoy or d > hoy + timedelta(days=30):
                        continue
                if d < hoy:
                    tag = "pasado"
                elif d == hoy:
                    tag = "hoy"
                else:
                    tag = "futuro"

            filtrados.append((t, tag))

        self.label_cantidad.config(text=str(len(filtrados)))

        for i, (t, tag) in enumerate(filtrados):
            fec = t["fecha"]
            if t["datetime"]:
                fec = formatear_fecha_relativa(t["datetime"].date())
            self.tabla.insert("", tk.END, iid=str(i), tags=(tag,),
                              values=(
                                  fec,
                                  t["hora"],
                                  t["hora_fin"],
                                  t["nombre"],
                                  t["pedido"].replace("\n", " "),
                                  t["tipo"],
                                  t["patente"],
                                  t["asesor"],
                                  t["telefono"],
                              ))

        self._filtrados = [t for t, _ in filtrados]

    def _mostrar_detalle(self, e):
        item = self.tabla.identify_row(e.y)
        if not item:
            return
        t = self._filtrados[int(item)]

        w = tk.Toplevel(self.ventana)
        w.title("Detalle del Turno")
        w.configure(bg="#ffffff")
        w.geometry("600x540")
        w.minsize(400, 300)

        canvas = tk.Canvas(w, bg="#ffffff", highlightthickness=0)
        scroll = tk.Scrollbar(w, orient=tk.VERTICAL, command=canvas.yview)
        main = tk.Frame(canvas, bg="#ffffff")
        main.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=main, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        def _on_mw(e):
            canvas.yview_scroll(-(e.delta // 30), "units")
        canvas.bind("<MouseWheel>", _on_mw)
        main.bind("<MouseWheel>", _on_mw)

        tk.Label(main, text="Detalle del Turno",
                 font=("Segoe UI", 22, "bold"),
                 bg="#ffffff", fg=AZUL).pack(pady=(25, 15))

        datos = [
            ("Nombre", t["nombre"]),
            ("Fecha", t["fecha"]),
            ("Horario", f"{t['hora']} - {t['hora_fin']}"),
            ("Tipo", t["tipo"]),
            ("Pedido", t["pedido"]),
            ("Patente / Vehículo", t["patente"]),
            ("Asesor", t["asesor"]),
            ("Teléfono", t["telefono"]),
            ("Email", t["email"]),
        ]
        if t["observaciones"]:
            datos.append(("Observaciones", t["observaciones"]))

        for label, valor in datos:
            frame = tk.Frame(main, bg="#ffffff")
            frame.pack(fill=tk.X, padx=30, pady=2)
            tk.Label(frame, text=label,
                     font=("Segoe UI", 15),
                     bg="#ffffff", fg="#555",
                     width=20, anchor="w").pack(side=tk.LEFT)
            tk.Label(frame, text=valor,
                     font=("Segoe UI", 15, "bold"),
                     bg="#ffffff", fg=AZUL,
                     anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Button(main, text="Cerrar",
                  font=("Segoe UI", 16, "bold"),
                  bg=AZUL, fg="#ffffff",
                  activebackground=AZUL_HEADER, activeforeground="#ffffff",
                  relief=tk.FLAT, bd=0, cursor="hand2",
                  padx=30, command=w.destroy).pack(pady=25)
