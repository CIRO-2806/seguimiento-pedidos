import tkinter as tk

from model.constants import COLORES_BG, COLORES_FG, AZUL


class FilaCliente(tk.Frame):
    def __init__(self, padre, datos, on_retirar, on_detalle):
        super().__init__(padre, bg="#ffffff")
        self.datos = datos
        self.on_retirar = on_retirar
        self.on_detalle = on_detalle

        self.color = "verde"
        self.configure(bg=COLORES_BG[self.color])

        self.bind("<Double-Button-1>", lambda e: self.on_detalle(self.datos["id"]))

        subpedidos = datos.get("subpedidos")
        if subpedidos:
            texto = " \u2014 ".join(subpedidos)
            lbl_pedido = tk.Label(self, text=texto,
                                  font=("Segoe UI", 13, "bold"),
                                  bg=COLORES_BG[self.color], fg=COLORES_FG[self.color],
                                  anchor="w")
            lbl_pedido.pack(side=tk.LEFT, padx=(12, 4), pady=8)
            self.ref_pedidos = lbl_pedido
            self.es_multiple = True
        else:
            lbl_pedido = tk.Label(self, text=datos["pedido"],
                                  font=("Segoe UI", 13, "bold"),
                                  bg=COLORES_BG[self.color], fg=COLORES_FG[self.color],
                                  width=8, anchor="w")
            lbl_pedido.pack(side=tk.LEFT, padx=(12, 4), pady=8)
            self.ref_pedidos = lbl_pedido
            self.es_multiple = False

        frame_nombre = tk.Frame(self, bg=COLORES_BG[self.color])
        frame_nombre.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=6)
        lbl_nombre = tk.Label(frame_nombre, text=datos["nombre"],
                              font=("Segoe UI", 13),
                              bg=COLORES_BG[self.color], fg=COLORES_FG[self.color],
                              anchor="w")
        lbl_nombre.pack(fill=tk.X)
        lbl_turno = tk.Label(frame_nombre, text=datos.get("turno", "SIN TURNO"),
                             font=("Segoe UI", 9),
                             bg=COLORES_BG[self.color], fg=COLORES_FG[self.color],
                             anchor="w")
        lbl_turno.pack(fill=tk.X)

        lbl_producto = tk.Label(self, text=datos.get("producto", ""),
                                font=("Segoe UI", 13),
                                bg=COLORES_BG[self.color], fg=COLORES_FG[self.color],
                                anchor="w", wraplength=170)
        lbl_producto.pack(side=tk.LEFT, padx=8, pady=8)

        self.lbl_tiempo = tk.Label(self, text="0:00",
                                    font=("Segoe UI", 14, "bold"),
                                   bg=COLORES_BG[self.color], fg=COLORES_FG[self.color],
                                   width=6, anchor="e")
        self.lbl_tiempo.pack(side=tk.LEFT, padx=8, pady=8)

        self.btn = tk.Button(self, text="Despachar",
                             font=("Segoe UI", 13, "bold"),
                             bg="#ffffff", fg=AZUL,
                             activebackground=COLORES_FG[self.color],
                             activeforeground=COLORES_BG[self.color],
                             relief=tk.RAISED, bd=1,
                             cursor="hand2",
                             padx=10, pady=2,
                             command=lambda: self.on_retirar(self.datos["id"]))
        self.btn.pack(side=tk.RIGHT, padx=(4, 12), pady=6)

        bind_widgets = [lbl_pedido, lbl_nombre, lbl_turno, lbl_producto, self.lbl_tiempo]
        for w in bind_widgets:
            w.bind("<Double-Button-1>", lambda e, i=self.datos["id"]: self.on_detalle(i))

        self.refs = {
            "nombre": lbl_nombre,
            "turno": lbl_turno,
            "producto": lbl_producto,
            "tiempo": self.lbl_tiempo,
        }
        self.frames = [frame_nombre]

    def actualizar(self, segundos):
        color = self._obtener_color(segundos)
        if color != self.color:
            self.color = color
            bg = COLORES_BG[color]
            fg = COLORES_FG[color]
            self.configure(bg=bg)
            for ref in self.refs.values():
                ref.configure(bg=bg, fg=fg)
            for f in self.frames:
                f.configure(bg=bg)
            self.lbl_tiempo.configure(bg=bg, fg=fg)
            self.btn.configure(bg="#ffffff", fg=AZUL,
                               activebackground=COLORES_FG[color],
                               activeforeground=COLORES_BG[color])
            self.ref_pedidos.configure(bg=bg, fg=fg)
        self.refs["tiempo"].configure(text=self._formatear(segundos))

    @staticmethod
    def _obtener_color(segundos):
        if segundos >= 1500:
            return "rojo"
        if segundos >= 1200:
            return "naranja"
        if segundos >= 600:
            return "amarillo"
        return "verde"

    @staticmethod
    def _formatear(segundos):
        m = segundos // 60
        s = segundos % 60
        return f"{m}:{s:02d}"
