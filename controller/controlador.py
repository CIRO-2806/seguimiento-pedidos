import tkinter as tk
from tkinter import ttk, messagebox
import time
import json
import os
import random

from model.constants import (
    PRODUCTOS, DATA_FILE, HISTORIAL_FILE,
    AZUL, AZUL_HEADER, AZUL_CLARO,
    COLORES_BG, COLORES_FG, LOGO_FILE,
)
from model.data_manager import cargar_lista_espera, guardar_lista_espera, guardar_historial
from view.fila_cliente import FilaCliente
from view.historial import VentanaHistorial
from view.turnos_calendly import VentanaTurnosCalendly


class ControlEspera:
    def __init__(self):
        self.clientes = []
        self.filas = []
        self.cargar()

        self.root = tk.Tk()
        self.root.title("Grupo Multi - Seguimiento de Tiempos de Entrega")
        self.root.configure(bg="#ffffff")
        self.root.state("zoomed")
        self.root.minsize(900, 600)
        ttk.Style().theme_use("clam")

        self.icono = tk.PhotoImage(file=LOGO_FILE)
        self.icono = self.icono.subsample(4, 4)
        self.root.iconphoto(True, self.icono)

        self.construir_ui()
        self.recargar_lista()
        self.root.after(1000, self.ciclo_reloj)

    def cargar(self):
        self.clientes = cargar_lista_espera()

    def guardar(self):
        guardar_lista_espera(self.clientes)

    def construir_ui(self):
        root = self.root

        barra = tk.Frame(root, bg=AZUL)
        barra.pack(fill=tk.X)

        frame_logo = tk.Frame(barra, bg=AZUL)
        frame_logo.pack(pady=8)

        logo_img = tk.PhotoImage(file=LOGO_FILE)
        logo_img = logo_img.subsample(3, 3)
        lbl_logo = tk.Label(frame_logo, image=logo_img, bg=AZUL)
        lbl_logo.image = logo_img
        lbl_logo.pack(side=tk.LEFT, padx=(15, 8))

        tk.Label(frame_logo, text="Grupo Multi - Seguimiento de Tiempos de Entrega",
                 font=("Segoe UI", 20, "bold"),
                 bg=AZUL, fg="#ffffff").pack(side=tk.LEFT)

        main = tk.Frame(root, bg="#ffffff")
        main.pack(fill=tk.BOTH, expand=True, padx=15, pady=12)

        # ---- Panel izquierdo ----
        izq = tk.Frame(main, bg="#ffffff")
        izq.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 15))
        izq.pack_propagate(False)
        izq.configure(width=320)

        izq_canvas = tk.Canvas(izq, bg="#ffffff", highlightthickness=0)
        izq_scrollbar = tk.Scrollbar(izq, orient="vertical", command=izq_canvas.yview)
        izq_scrollable = tk.Frame(izq_canvas, bg="#ffffff")

        izq_scrollable.bind("<Configure>",
                            lambda e: izq_canvas.configure(scrollregion=izq_canvas.bbox("all")))
        izq_canvas.bind("<Configure>",
                        lambda e: izq_canvas.itemconfig(izq_canvas_window, width=e.width))
        izq_canvas_window = izq_canvas.create_window((0, 0), window=izq_scrollable, anchor="nw")
        izq_canvas.configure(yscrollcommand=izq_scrollbar.set)

        izq_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        izq_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        def _on_izq_scroll(e):
            izq_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        izq_canvas.bind("<MouseWheel>", _on_izq_scroll)

        tk.Label(izq_scrollable, text="Datos del Pedido",
                 font=("Segoe UI", 16, "bold"),
                 bg="#ffffff", fg=AZUL).pack(pady=(0, 8), anchor="w")

        # Tipo de pedido
        self.tipo_pedido = tk.StringVar(value="unico")
        tk.Label(izq_scrollable, text="Tipo de Pedido",
                 font=("Segoe UI", 14),
                 bg="#ffffff", fg="#555", anchor="w").pack(fill=tk.X)
        frame_tipo = tk.Frame(izq_scrollable, bg="#ffffff")
        frame_tipo.pack(fill=tk.X, pady=(0, 6))
        tk.Radiobutton(frame_tipo, text="Único", variable=self.tipo_pedido, value="unico",
                       font=("Segoe UI", 18), bg="#ffffff", fg="#555",
                       activebackground="#ffffff", activeforeground="#555",
                       selectcolor="#ffffff", cursor="hand2",
                       command=self._toggle_tipo_pedido).pack(side=tk.LEFT, padx=(0, 15))
        tk.Radiobutton(frame_tipo, text="Múltiple", variable=self.tipo_pedido, value="multiple",
                       font=("Segoe UI", 18), bg="#ffffff", fg="#555",
                       activebackground="#ffffff", activeforeground="#555",
                       selectcolor="#ffffff", cursor="hand2",
                       command=self._toggle_tipo_pedido).pack(side=tk.LEFT)

        self.label_pedido = tk.Label(izq_scrollable, text="N\u00b0 de Pedido",
                                      font=("Segoe UI", 14),
                                      bg="#ffffff", fg="#555", anchor="w")
        self.label_pedido.pack(fill=tk.X)
        self.input_pedido = tk.Entry(izq_scrollable, font=("Segoe UI", 15),
                                      bg="#ffffff", fg=AZUL,
                                      insertbackground=AZUL,
                                      relief=tk.SOLID, bd=2)
        self.input_pedido.pack(fill=tk.X, pady=(2, 8), ipady=4)
        self.input_pedido.bind("<Return>", lambda e: self.input_nombre.focus_set())

        tk.Label(izq_scrollable, text="Nombre y Apellido",
                 font=("Segoe UI", 14),
                 bg="#ffffff", fg="#555", anchor="w").pack(fill=tk.X)
        self.input_nombre = tk.Entry(izq_scrollable, font=("Segoe UI", 15),
                                      bg="#ffffff", fg=AZUL,
                                      insertbackground=AZUL,
                                      relief=tk.SOLID, bd=2)
        self.input_nombre.pack(fill=tk.X, pady=(2, 6), ipady=4)
        self.input_nombre.bind("<Return>", lambda e: self.input_turno.focus_set())

        tk.Label(izq_scrollable, text="Horario del Turno (HH:MM)",
                 font=("Segoe UI", 14),
                 bg="#ffffff", fg="#555", anchor="w").pack(fill=tk.X)
        self.input_turno = tk.Entry(izq_scrollable, font=("Segoe UI", 15),
                                     bg="#ffffff", fg=AZUL,
                                     insertbackground=AZUL,
                                     relief=tk.SOLID, bd=2)
        self.input_turno.pack(fill=tk.X, pady=(2, 12), ipady=4)
        self.input_turno.bind("<Return>", lambda e: self.agregar())

        btn_agregar = tk.Button(izq_scrollable, text="Agregar",
                                font=("Segoe UI", 15, "bold"),
                                bg=AZUL, fg="#ffffff",
                                activebackground=AZUL_HEADER,
                                activeforeground="#ffffff",
                                relief=tk.FLAT, bd=0, cursor="hand2",
                                command=self.agregar)
        btn_agregar.pack(fill=tk.X, ipady=5)

        btn_limpiar = tk.Button(izq_scrollable, text="Limpiar Todos",
                                font=("Segoe UI", 15),
                                bg="#e0e0e0", fg="#666",
                                activebackground="#cccccc",
                                activeforeground="#333",
                                relief=tk.FLAT, bd=0, cursor="hand2",
                                command=self.limpiar_todos)
        btn_limpiar.pack(fill=tk.X, pady=(6, 0), ipady=5)

        btn_historial = tk.Button(izq_scrollable, text="Ver Historial",
                                  font=("Segoe UI", 15),
                                  bg="#e8ecf1", fg="#888",
                                  activebackground="#d0d4dd",
                                  activeforeground="#555",
                                  relief=tk.FLAT, bd=0, cursor="hand2",
                                  command=self.abrir_historial)
        btn_historial.pack(fill=tk.X, pady=(8, 0), ipady=8)

        btn_turnos = tk.Button(izq_scrollable, text="Turnos Calendly",
                                font=("Segoe UI", 15),
                                bg="#1a6b3c", fg="#ffffff",
                                activebackground="#145530",
                                activeforeground="#ffffff",
                                relief=tk.FLAT, bd=0, cursor="hand2",
                                command=self.abrir_turnos)
        btn_turnos.pack(fill=tk.X, pady=(6, 0), ipady=8)

        # ---- Panel derecho ----
        der = tk.Frame(main, bg="#ffffff")
        der.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Header
        header = tk.Frame(der, bg="#ffffff")
        header.pack(fill=tk.X, pady=(5, 10))

        tk.Label(header, text="Lista de Espera",
                 font=("Segoe UI", 19, "bold"),
                 bg="#ffffff", fg=AZUL).pack(side=tk.LEFT)

        self.label_contador = tk.Label(header, text="0",
                                       font=("Segoe UI", 15, "bold"),
                                       bg=AZUL, fg="#ffffff",
                                       padx=16, pady=2)
        self.label_contador.pack(side=tk.RIGHT)

        # Cabecera de columnas
        cabecera = tk.Frame(der, bg=AZUL_HEADER)
        cabecera.pack(fill=tk.X)

        for texto, ancho in [("Pedido", 12), ("Nombre", 1), ("Producto", 25), ("Tiempo", 14), ("", 14)]:
            tk.Label(cabecera, text=texto,
                     font=("Segoe UI", 13, "bold"),
                     bg=AZUL_HEADER, fg="#ffffff",
                     width=ancho if ancho > 1 else None,
                     anchor="w", padx=12, pady=7).pack(side=tk.LEFT,
                                                        fill=tk.X if ancho == 1 else None,
                                                        expand=(ancho == 1))

        # Canvas + Scrollbar para la lista
        self.canvas = tk.Canvas(der, bg="#ffffff", highlightthickness=0)
        scroll = tk.Scrollbar(der, orient="vertical", command=self.canvas.yview)
        self.scrollable = tk.Frame(self.canvas, bg="#ffffff")

        self.scrollable.bind("<Configure>",
                             lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable, anchor="nw")
        self.canvas.configure(yscrollcommand=scroll.set)

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Scroll con rueda del mouse
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Label vacío
        self.label_vacio = tk.Label(der, text="No hay clientes esperando",
                                     font=("Segoe UI", 24),
                                    bg="#ffffff", fg="#bbbbbb")

    def _toggle_tipo_pedido(self):
        if self.tipo_pedido.get() == "multiple":
            self.label_pedido.config(text="N\u00b0 de Pedidos (separados por coma)")
            self.input_pedido.delete(0, tk.END)
        else:
            self.label_pedido.config(text="N\u00b0 de Pedido")
            self.input_pedido.delete(0, tk.END)

    def mostrar_aviso_superior(self, pedido_str, nombre):
        total_len = len(pedido_str) + len(nombre)
        if total_len > 60:
            label_size = 16
            ancho = 650
        elif total_len > 30:
            label_size = 19
            ancho = 600
        else:
            label_size = 22
            ancho = 550

        w = tk.Toplevel(self.root)
        w.title("AVISO")
        w.configure(bg="#4a1a1a")
        w.geometry(f"{ancho}x500")
        w.resizable(True, True)
        w.attributes("-topmost", True)
        w.grab_set()

        main = tk.Frame(w, bg="#4a1a1a")
        main.pack(fill=tk.BOTH, expand=True, padx=25, pady=20)

        tk.Label(main, text="\u26A0\uFE0F",
                 font=("Segoe UI", 50),
                 bg="#4a1a1a", fg="#ff4444").pack()

        tk.Label(main, text="\u00a1AVISO IMPORTANTE!",
                 font=("Segoe UI", 26, "bold"),
                 bg="#4a1a1a", fg="#ff6666").pack(pady=(5, 8))

        tk.Label(main, text="Este cliente ya lleva m\u00e1s de",
                 font=("Segoe UI", 16),
                 bg="#4a1a1a", fg="#ffffff").pack()

        tk.Label(main, text="15 MINUTOS",
                 font=("Segoe UI", 34, "bold"),
                 bg="#4a1a1a", fg="#ff4444").pack(pady=6)

        tk.Label(main, text="Avisar a un superior del pedido:",
                 font=("Segoe UI", 15),
                 bg="#4a1a1a", fg="#dddddd").pack()

        frame_pedido = tk.Frame(main, bg="#6b0000")
        frame_pedido.pack(fill=tk.X, pady=10, ipady=8)
        tk.Label(frame_pedido, text=f"N\u00b0 {pedido_str}",
                 font=("Segoe UI", label_size, "bold"),
                 bg="#6b0000", fg="#ffffff", wraplength=ancho - 80).pack()
        tk.Label(frame_pedido, text=f"Cliente: {nombre}",
                 font=("Segoe UI", label_size),
                 bg="#6b0000", fg="#dddddd", wraplength=ancho - 80).pack()

        btn = tk.Button(main, text="Entendido",
                        font=("Segoe UI", 20, "bold"),
                        bg="#ff4444", fg="#ffffff",
                        activebackground="#cc0000",
                        activeforeground="#ffffff",
                        relief=tk.FLAT, bd=0, cursor="hand2",
                        command=w.destroy)
        btn.pack(fill=tk.X, ipady=10)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ---- LÓGICA ----

    def agregar(self):
        pedido_raw = self.input_pedido.get().strip()
        nombre = self.input_nombre.get().strip()
        turno = self.input_turno.get().strip() or "SIN TURNO"
        if not pedido_raw or not nombre:
            messagebox.showwarning("Faltan datos",
                                   "Complete el N\u00b0 de pedido y el nombre del cliente.")
            return

        es_multiple = self.tipo_pedido.get() == "multiple"
        ahora = int(time.time())

        if es_multiple:
            subpedidos = [p.strip() for p in pedido_raw.split(",") if p.strip()]
            if not subpedidos:
                messagebox.showwarning("Faltan datos", "Ingrese al menos un N\u00b0 de pedido.")
                return
            self.clientes.append({
                "id": f"{int(time.time() * 1000):x}{random.randint(0, 999):03x}",
                "pedido": ", ".join(subpedidos),
                "nombre": nombre,
                "turno": turno,
                "subpedidos": subpedidos,
                "producto": random.choice(PRODUCTOS),
                "ingreso": ahora,
                "avisado": False
            })
        else:
            self.clientes.append({
                "id": f"{int(time.time() * 1000):x}{random.randint(0, 999):03x}",
                "pedido": pedido_raw,
                "nombre": nombre,
                "turno": turno,
                "producto": random.choice(PRODUCTOS),
                "ingreso": ahora,
                "avisado": False
            })
        self.guardar()
        self.recargar_lista()
        self.input_pedido.delete(0, tk.END)
        self.input_nombre.delete(0, tk.END)
        self.input_turno.delete(0, tk.END)
        self.input_pedido.focus_set()

    def retirar(self, cliente_id):
        cliente = next((c for c in self.clientes if c["id"] == cliente_id), None)
        if not cliente:
            return
        if messagebox.askyesno("Despachar Producto",
                               "\u00bfEst\u00e1 seguro de marcar este producto como despachado?"):
            ahora = int(time.time())
            segundos = ahora - cliente["ingreso"]
            registro = {
                "pedido": cliente["pedido"],
                "nombre": cliente["nombre"],
                "turno": cliente.get("turno", "SIN TURNO"),
                "producto": cliente.get("producto", ""),
                "tiempo_segundos": segundos,
                "tiempo_formateado": FilaCliente._formatear(segundos),
                "inicio": time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(cliente["ingreso"])),
                "fin": time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(ahora)),
                "estado": "Despachado",
                "demora": "LATE" if segundos >= 1800 else "ON TIME",
            }
            subpedidos = cliente.get("subpedidos")
            if subpedidos:
                registro["subpedidos"] = subpedidos
            guardar_historial(registro)

            self.clientes = [c for c in self.clientes if c["id"] != cliente_id]
            self.guardar()
            self.recargar_lista()

    def limpiar_todos(self):
        if not self.clientes:
            return
        if messagebox.askyesno("Limpiar Todos",
                               "\u00bfEst\u00e1 seguro de limpiar toda la lista de espera?"):
            self.clientes = []
            self.guardar()
            self.recargar_lista()

    def recargar_lista(self):
        for fila in self.filas:
            fila.destroy()
        self.filas.clear()

        self.clientes.sort(key=lambda c: c["ingreso"])

        if self.clientes:
            self.label_vacio.pack_forget()
            self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        else:
            self.canvas.pack_forget()
            self.label_vacio.pack(expand=True)

        self.label_contador.config(text=str(len(self.clientes)))

        ahora = int(time.time())
        for c in self.clientes:
            fila = FilaCliente(self.scrollable, c, self.retirar, self.mostrar_detalle)
            fila.pack(fill=tk.X, padx=0, pady=1)
            fila.actualizar(ahora - c["ingreso"])
            self.filas.append(fila)

        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def actualizar_reloj(self):
        ahora = int(time.time())
        for fila in self.filas:
            segundos = ahora - fila.datos["ingreso"]
            fila.actualizar(segundos)
            if segundos >= 900 and not fila.datos.get("avisado"):
                fila.datos["avisado"] = True
                self.guardar()
                pedidos = fila.datos.get("subpedidos", [fila.datos["pedido"]])
                texto = ", ".join(pedidos)
                self.mostrar_aviso_superior(texto, fila.datos["nombre"])

    def ciclo_reloj(self):
        self.actualizar_reloj()
        self.root.after(1000, self.ciclo_reloj)

    def mostrar_detalle(self, cliente_id):
        cliente = next((c for c in self.clientes if c["id"] == cliente_id), None)
        if not cliente:
            return

        ahora = int(time.time())
        segundos = ahora - cliente["ingreso"]
        color = FilaCliente._obtener_color(segundos)

        ventana = tk.Toplevel(self.root)
        ventana.title("Detalle del Cliente")
        ventana.configure(bg="#ffffff")
        ventana.geometry("500x500")
        ventana.resizable(False, False)

        main = tk.Frame(ventana, bg=COLORES_BG[color])
        main.pack(fill=tk.BOTH, expand=True)

        tk.Label(main, text="Detalle del Cliente",
                 font=("Segoe UI", 22, "bold"),
                 bg=COLORES_BG[color], fg=COLORES_FG[color]).pack(pady=(25, 15))

        datos = [
            ("Nombre", cliente["nombre"]),
            ("Turno", cliente.get("turno", "SIN TURNO")),
            ("Producto", cliente.get("producto", "")),
            ("Hora de Ingreso", time.strftime("%H:%M:%S", time.localtime(cliente["ingreso"]))),
            ("Esperando", FilaCliente._formatear(segundos)),
        ]

        for label, valor in datos:
            frame = tk.Frame(main, bg=COLORES_BG[color])
            frame.pack(fill=tk.X, padx=30, pady=3)
            tk.Label(frame, text=label,
                     font=("Segoe UI", 15),
                     bg=COLORES_BG[color], fg=COLORES_FG[color],
                     width=18, anchor="w").pack(side=tk.LEFT)
            tk.Label(frame, text=valor,
                     font=("Segoe UI", 15, "bold"),
                     bg=COLORES_BG[color], fg=COLORES_FG[color],
                     anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Subpedidos
        subpedidos = cliente.get("subpedidos")
        if subpedidos:
            tk.Frame(main, bg=COLORES_FG[color], height=1).pack(fill=tk.X, padx=30, pady=10)
            tk.Label(main, text="Pedidos:",
                     font=("Segoe UI", 15, "bold"),
                     bg=COLORES_BG[color], fg=COLORES_FG[color],
                     anchor="w").pack(fill=tk.X, padx=30)
            for p in subpedidos:
                frame_sub = tk.Frame(main, bg=COLORES_BG[color])
                frame_sub.pack(fill=tk.X, padx=40, pady=2)
                tk.Label(frame_sub, text=f"  #  {p}",
                         font=("Segoe UI", 15),
                         bg=COLORES_BG[color], fg=COLORES_FG[color],
                         anchor="w").pack(side=tk.LEFT)
        else:
            tk.Frame(main, bg=COLORES_FG[color], height=1).pack(fill=tk.X, padx=30, pady=10)
            tk.Label(main, text=f"Pedido: #{cliente['pedido']}",
                     font=("Segoe UI", 15),
                     bg=COLORES_BG[color], fg=COLORES_FG[color],
                     anchor="w").pack(fill=tk.X, padx=30)

        tk.Button(main, text="Cerrar",
                  font=("Segoe UI", 16, "bold"),
                  bg="#ffffff", fg=AZUL,
                  activebackground="#e0e0e0", activeforeground=AZUL,
                  relief=tk.FLAT, bd=0, cursor="hand2",
                  padx=30, command=ventana.destroy).pack(pady=25)

    def abrir_historial(self):
        VentanaHistorial(self.root)

    def abrir_turnos(self):
        VentanaTurnosCalendly(self.root)

    def run(self):
        self.root.mainloop()
