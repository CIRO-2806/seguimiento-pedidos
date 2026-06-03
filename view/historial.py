import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import json
import os

from model.constants import AZUL, AZUL_HEADER, HISTORIAL_FILE
from model.data_manager import cargar_historial


class VentanaHistorial:
    def __init__(self, padre):
        self.ventana = tk.Toplevel(padre)
        self.ventana.title("Grupo Multi - Historial")
        self.ventana.configure(bg="#ffffff")
        self.ventana.state("zoomed")
        self.ventana.minsize(900, 500)

        barra = tk.Frame(self.ventana, bg=AZUL)
        barra.pack(fill=tk.X)
        tk.Label(barra, text="Grupo Multi - Historial",
                 font=("Segoe UI", 20, "bold"),
                 bg=AZUL, fg="#ffffff", padx=20, pady=10).pack()

        frame_filtro = tk.Frame(self.ventana, bg="#ffffff")
        frame_filtro.pack(fill=tk.X, padx=25, pady=(15, 10))

        tk.Label(frame_filtro, text="Filtrar por:",
                 font=("Segoe UI", 13),
                 bg="#ffffff", fg="#555").pack(side=tk.LEFT, padx=(0, 8))

        self.filtro_campo = ttk.Combobox(frame_filtro,
                                          values=["Todos", "N\u00b0 Pedido", "Nombre", "Turno", "Producto", "Fecha", "Demora"],
                                          state="readonly",
                                          font=("Segoe UI", 13),
                                          width=12)
        self.filtro_campo.set("Todos")
        self.filtro_campo.pack(side=tk.LEFT, padx=(0, 8))
        self.filtro_campo.bind("<<ComboboxSelected>>", lambda e: self.filtrar())

        self.input_filtro = tk.Entry(frame_filtro,
                                      font=("Segoe UI", 16),
                                      bg="#ffffff", fg=AZUL,
                                      insertbackground=AZUL,
                                      relief=tk.SOLID, bd=2)
        self.input_filtro.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6)
        self.input_filtro.bind("<KeyRelease>", lambda e: self.filtrar())

        btn_filtrar = tk.Button(frame_filtro, text="Filtrar",
                                font=("Segoe UI", 13, "bold"),
                                bg=AZUL, fg="#ffffff",
                                activebackground=AZUL_HEADER,
                                activeforeground="#ffffff",
                                relief=tk.FLAT, bd=0, cursor="hand2",
                                padx=20,
                                command=self.filtrar)
        btn_filtrar.pack(side=tk.LEFT, padx=(8, 0), ipady=2)

        btn_exportar = tk.Button(frame_filtro, text="Exportar",
                                 font=("Segoe UI", 13, "bold"),
                                 bg="#27ae60", fg="#ffffff",
                                 activebackground="#219a52",
                                 activeforeground="#ffffff",
                                 relief=tk.FLAT, bd=0, cursor="hand2",
                                 padx=20,
                                 command=self.exportar_csv)
        btn_exportar.pack(side=tk.LEFT, padx=(8, 0), ipady=2)

        btn_metricas = tk.Button(frame_filtro, text="Métricas",
                                 font=("Segoe UI", 13, "bold"),
                                 bg="#8e44ad", fg="#ffffff",
                                 activebackground="#7d3c98",
                                 activeforeground="#ffffff",
                                 relief=tk.FLAT, bd=0, cursor="hand2",
                                 padx=20,
                                 command=self.mostrar_metricas)
        btn_metricas.pack(side=tk.LEFT, padx=(8, 0), ipady=2)

        lbl_cant = tk.Label(frame_filtro, text="Registros:",
                            font=("Segoe UI", 13),
                            bg="#ffffff", fg="#555")
        lbl_cant.pack(side=tk.LEFT, padx=(15, 5))
        self.label_cantidad = tk.Label(frame_filtro, text="0",
                                       font=("Segoe UI", 13, "bold"),
                                       bg="#ffffff", fg=AZUL)
        self.label_cantidad.pack(side=tk.LEFT)

        frame_tabla = tk.Frame(self.ventana, bg="#ffffff")
        frame_tabla.pack(fill=tk.BOTH, expand=True, padx=25, pady=(0, 15))

        columnas = ("pedido", "nombre", "turno", "producto", "tiempo", "inicio", "fin", "estado", "demora")
        self.tabla = ttk.Treeview(frame_tabla, columns=columnas, show="headings",
                                  selectmode="none")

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

        self.tabla.heading("pedido", text="Pedido")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("turno", text="Turno")
        self.tabla.heading("producto", text="Producto")
        self.tabla.heading("tiempo", text="Tiempo")
        self.tabla.heading("inicio", text="Inicio")
        self.tabla.heading("fin", text="Fin")
        self.tabla.heading("estado", text="Estado")
        self.tabla.heading("demora", text="Demora")

        self.tabla.column("pedido", width=120, anchor="center")
        self.tabla.column("nombre", width=250, anchor="w")
        self.tabla.column("turno", width=100, anchor="center")
        self.tabla.column("producto", width=280, anchor="w")
        self.tabla.column("tiempo", width=100, anchor="center")
        self.tabla.column("inicio", width=180, anchor="center")
        self.tabla.column("fin", width=180, anchor="center")
        self.tabla.column("estado", width=150, anchor="center")
        self.tabla.column("demora", width=120, anchor="center")

        self.tabla.tag_configure("late", foreground="#e74c3c")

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

        self.cargar_datos()

    def _scroll_y(self, e):
        self.tabla.yview_scroll(-(e.delta // 15), "units")

    def _scroll_x(self, e):
        self.tabla.xview_scroll(-(e.delta // 15), "units")

    def cargar_datos(self):
        self.registros = cargar_historial()
        self.filtrar()

    def filtrar(self, event=None):
        texto = self.input_filtro.get().strip().lower()
        campo = self.filtro_campo.get()
        if not hasattr(self, 'tabla'):
            return
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        filtrados = self.registros
        if texto:
            if campo == "N\u00b0 Pedido":
                filtrados = [r for r in self.registros if texto in str(r.get("pedido", "")).lower()]
            elif campo == "Nombre":
                filtrados = [r for r in self.registros if texto in str(r.get("nombre", "")).lower()]
            elif campo == "Turno":
                filtrados = [r for r in self.registros if texto in str(r.get("turno", "")).lower()]
            elif campo == "Demora":
                filtrados = [r for r in self.registros if texto in str(r.get("demora", "")).lower()]
            elif campo == "Producto":
                filtrados = [r for r in self.registros if texto in str(r.get("producto", "")).lower()]
            elif campo == "Fecha":
                filtrados = [r for r in self.registros
                             if texto in str(r.get("inicio", "")).lower()
                             or texto in str(r.get("fin", "")).lower()]
            else:
                filtrados = [
                    r for r in self.registros
                    if texto in str(r.get("pedido", "")).lower()
                    or texto in str(r.get("nombre", "")).lower()
                    or texto in str(r.get("turno", "")).lower()
                    or texto in str(r.get("producto", "")).lower()
                    or texto in str(r.get("tiempo_formateado", "")).lower()
                    or texto in str(r.get("inicio", "")).lower()
                    or texto in str(r.get("fin", "")).lower()
                    or texto in str(r.get("estado", "")).lower()
                    or texto in str(r.get("demora", "")).lower()
                ]

        self.label_cantidad.config(text=str(len(filtrados)))

        for i, r in enumerate(filtrados):
            demora = r.get("demora", "")
            self.tabla.insert("", tk.END, iid=str(i),
                              tags=("late",) if demora == "LATE" else (),
                              values=(
                                  r.get("pedido", ""),
                                  r.get("nombre", ""),
                                  r.get("turno", ""),
                                  r.get("producto", ""),
                                  r.get("tiempo_formateado", ""),
                                  r.get("inicio", ""),
                                  r.get("fin", ""),
                                  r.get("estado", "Despachado"),
                                  demora,
                              ))

        self._filtrados = filtrados

    def _mostrar_detalle(self, e):
        item = self.tabla.identify_row(e.y)
        if not item:
            return
        r = self._filtrados[int(item)]

        w = tk.Toplevel(self.ventana)
        w.title("Detalle del Historial")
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

        tk.Label(main, text="Detalle del Cliente",
                 font=("Segoe UI", 22, "bold"),
                 bg="#ffffff", fg=AZUL).pack(pady=(25, 15))

        datos = [
            ("Nombre", r.get("nombre", "")),
            ("Turno", r.get("turno", "SIN TURNO")),
            ("Producto", r.get("producto", "")),
            ("Tiempo", r.get("tiempo_formateado", "")),
            ("Inicio", r.get("inicio", "")),
            ("Fin", r.get("fin", "")),
            ("Estado", r.get("estado", "Despachado")),
            ("Demora", r.get("demora", "")),
        ]
        for label, valor in datos:
            frame = tk.Frame(main, bg="#ffffff")
            frame.pack(fill=tk.X, padx=30, pady=2)
            tk.Label(frame, text=label,
                     font=("Segoe UI", 15),
                     bg="#ffffff", fg="#555",
                     width=18, anchor="w").pack(side=tk.LEFT)
            tk.Label(frame, text=valor,
                     font=("Segoe UI", 15, "bold"),
                     bg="#ffffff", fg=AZUL,
                     anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)

        subpedidos = r.get("subpedidos")
        if subpedidos:
            tk.Frame(main, bg="#cccccc", height=1).pack(fill=tk.X, padx=30, pady=8)
            tk.Label(main, text="Pedidos:",
                     font=("Segoe UI", 15, "bold"),
                     bg="#ffffff", fg=AZUL,
                     anchor="w").pack(fill=tk.X, padx=30)
            for p in subpedidos:
                frame_sub = tk.Frame(main, bg="#ffffff")
                frame_sub.pack(fill=tk.X, padx=40, pady=1)
                tk.Label(frame_sub, text=f"  #  {p}",
                         font=("Segoe UI", 15),
                         bg="#ffffff", fg="#555",
                         anchor="w").pack(side=tk.LEFT)
        else:
            tk.Frame(main, bg="#cccccc", height=1).pack(fill=tk.X, padx=30, pady=8)
            tk.Label(main, text=f"Pedido: #{r.get('pedido', '')}",
                     font=("Segoe UI", 15),
                     bg="#ffffff", fg="#555",
                     anchor="w").pack(fill=tk.X, padx=30)

        tk.Button(main, text="Cerrar",
                  font=("Segoe UI", 16, "bold"),
                  bg=AZUL, fg="#ffffff",
                  activebackground=AZUL_HEADER, activeforeground="#ffffff",
                  relief=tk.FLAT, bd=0, cursor="hand2",
                  padx=30, command=w.destroy).pack(pady=25)

    def exportar_csv(self):
        if not hasattr(self, '_filtrados') or not self._filtrados:
            messagebox.showinfo("Exportar", "No hay datos para exportar.")
            return
        archivo = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            title="Exportar historial como CSV"
        )
        if not archivo:
            return
        campos = ["pedido", "nombre", "turno", "producto", "tiempo_formateado",
                  "inicio", "fin", "estado", "demora"]
        encabezados = ["Pedido", "Nombre", "Turno", "Producto", "Tiempo",
                       "Inicio", "Fin", "Estado", "Demora"]
        try:
            with open(archivo, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow(encabezados)
                for r in self._filtrados:
                    w.writerow([r.get(c, "") for c in campos])
            messagebox.showinfo("Exportar", f"Exportado correctamente:\n{archivo}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar:\n{e}")

    def mostrar_metricas(self):
        if not hasattr(self, '_filtrados') or not self._filtrados:
            messagebox.showinfo("Métricas", "No hay datos para calcular métricas.")
            return
        r = self._filtrados

        tiempos = [x["tiempo_segundos"] for x in r if "tiempo_segundos" in x]
        if not tiempos:
            messagebox.showinfo("Métricas", "No hay datos de tiempo disponibles.")
            return

        prom = sum(tiempos) / len(tiempos)
        mini = min(tiempos)
        maxi = max(tiempos)

        on_time = sum(1 for x in r if x.get("demora") == "ON TIME")
        late = sum(1 for x in r if x.get("demora") == "LATE")
        total = len(r)
        pct_on = on_time / total * 100
        pct_late = late / total * 100

        sub_counts = [len(x.get("subpedidos", [])) for x in r if x.get("subpedidos")]
        prom_sub = sum(sub_counts) / len(sub_counts) if sub_counts else 0

        def fmt(s):
            m = int(s // 60)
            seg = int(s % 60)
            return f"{m}:{seg:02d}"

        w = tk.Toplevel(self.ventana)
        w.title("Métricas")
        w.configure(bg="#ffffff")
        w.geometry("650x580")
        w.resizable(False, False)
        w.grab_set()

        main = tk.Frame(w, bg="#ffffff")
        main.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)

        tk.Label(main, text="Metricas",
                 font=("Segoe UI", 22, "bold"),
                 bg="#ffffff", fg=AZUL).pack(pady=(0, 15))

        items = [
            ("Lead Time Promedio", fmt(prom)),
            ("Tiempo Minimo", fmt(mini)),
            ("Tiempo Maximo", fmt(maxi)),
            ("", ""),
            (f"ON TIME ({on_time})", f"{pct_on:.1f}%"),
            (f"LATE ({late})", f"{pct_late:.1f}%"),
            ("", ""),
            ("Promedio Subpedidos (multiples)", f"{prom_sub:.1f}" if sub_counts else "N/A"),
        ]

        for label, valor in items:
            if not label and not valor:
                tk.Frame(main, bg="#e0e0e0", height=1).pack(fill=tk.X, pady=6)
                continue
            frame = tk.Frame(main, bg="#ffffff")
            frame.pack(fill=tk.X, pady=2)
            tk.Label(frame, text=label,
                     font=("Segoe UI", 14),
                     bg="#ffffff", fg="#555",
                     anchor="w").pack(side=tk.LEFT)
            tk.Label(frame, text=valor,
                     font=("Segoe UI", 14, "bold"),
                     bg="#ffffff", fg=AZUL,
                     anchor="e").pack(side=tk.RIGHT)

        tk.Button(main, text="Cerrar",
                  font=("Segoe UI", 16, "bold"),
                  bg=AZUL, fg="#ffffff",
                  activebackground=AZUL_HEADER, activeforeground="#ffffff",
                  relief=tk.FLAT, bd=0, cursor="hand2",
                  padx=30, command=w.destroy).pack(pady=(20, 0))
