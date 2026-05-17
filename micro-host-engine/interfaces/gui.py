import queue
from typing import Any
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from core.engine import Engine
from core.event_bus import bus, ENGINE_START, ENGINE_ERROR, ENGINE_STOPPED
from core.event_bus import JDK_CHECKING, JDK_DOWNLOADING, JDK_READY
from core.event_bus import TUNNEL_STARTING, TUNNEL_CONNECTED, TUNNEL_CLAIM_REQUIRED, TUNNEL_STOPPED

# Configuración global del tema moderno
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class EngineGUI:
    """
    Interfaz Gráfica Moderna (CustomTkinter) y Thread-Safe.
    Utiliza un diseño de modo oscuro y componentes nativos redondeados.
    """
    
    def __init__(self, engine: Engine):
        self.engine: Engine = engine
        self.root = ctk.CTk()
        self.root.title("Micro Host Engine ZBB")
        self.root.geometry("450x380")
        self.root.resizable(False, False)
        
        # Cola estricta y segura para paso de mensajes inter-hilo
        self.event_queue: queue.Queue[tuple[str, Any, Any]] = queue.Queue()
        
        self._build_ui()
        self._register_events()
        
        # Sobrescritura de protocolo de cierre para Anti-Zombies
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Bucle pasivo inicializado en el MainThread (root.after)
        self.root.after(100, self._check_event_queue)
        
        self._is_running: bool = False

    def _build_ui(self) -> None:
        """Construye un layout moderno utilizando CustomTkinter."""
        # Frame Principal
        self.main_frame = ctk.CTkFrame(self.root, corner_radius=15)
        self.main_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Título
        self.lbl_title = ctk.CTkLabel(self.main_frame, text="ZBB Micro Host", font=ctk.CTkFont(size=20, weight="bold"))
        self.lbl_title.pack(pady=(20, 5))
        
        # Indicadores de Estado
        self.lbl_status = ctk.CTkLabel(self.main_frame, text="⚫ Apagado", font=ctk.CTkFont(size=15, weight="bold"), text_color="gray")
        self.lbl_status.pack(pady=(0, 5))
        
        self.lbl_info = ctk.CTkLabel(self.main_frame, text="Motor listo para arrancar.", font=ctk.CTkFont(size=12), text_color="gray")
        self.lbl_info.pack(pady=(0, 20))
        
        # Contenedor de Conexión
        self.data_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.data_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        self.lbl_ip = ctk.CTkLabel(self.data_frame, text="IP Pública:", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_ip.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        self.txt_ip = ctk.CTkEntry(self.data_frame, width=200, state="disabled")
        self.txt_ip.grid(row=0, column=1, padx=5, pady=5)
        
        self.btn_copy = ctk.CTkButton(self.data_frame, text="Copiar", width=60, command=self._copy_ip, state="disabled")
        self.btn_copy.grid(row=0, column=2, padx=5, pady=5)
        
        # Botón de Acción Principal
        self.btn_toggle = ctk.CTkButton(
            self.main_frame, 
            text="▶ Iniciar Motor", 
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40,
            command=self._toggle_engine
        )
        self.btn_toggle.pack(fill="x", padx=20, pady=(10, 20))

    def _register_events(self) -> None:
        """Suscribe callbacks que SOLO inyectan a la cola (Thread-Safe)."""
        bus.subscribe(ENGINE_START, lambda: self.event_queue.put(('info', "Iniciando Motor...", "yellow")))
        bus.subscribe(JDK_CHECKING, lambda: self.event_queue.put(('info', "Verificando JDK local...", "yellow")))
        bus.subscribe(JDK_DOWNLOADING, lambda: self.event_queue.put(('info', "Descargando JDK 21 LTS...", "yellow")))
        bus.subscribe(TUNNEL_STARTING, lambda: self.event_queue.put(('info', "Preparando túnel playit...", "yellow")))
        bus.subscribe(TUNNEL_CLAIM_REQUIRED, lambda claim_link: self.event_queue.put(('claim', claim_link, None)))
        bus.subscribe(TUNNEL_CONNECTED, lambda public_address: self.event_queue.put(('connected', public_address, None)))
        bus.subscribe(ENGINE_ERROR, lambda error: self.event_queue.put(('error', error, None)))
        bus.subscribe(ENGINE_STOPPED, lambda: self.event_queue.put(('stopped', None, None)))

    def _check_event_queue(self) -> None:
        """Drena y procesa la cola de forma segura desde el hilo primario."""
        try:
            while True:
                event_type, payload, color = self.event_queue.get_nowait()
                
                if event_type == 'info':
                    self.lbl_status.configure(text="🟡 Trabajando...", text_color="#E5C07B")
                    self.lbl_info.configure(text=payload)
                    
                elif event_type == 'claim':
                    self.lbl_status.configure(text="🟡 Requiere Vinculación", text_color="#E5C07B")
                    self.lbl_info.configure(text="Revisa la alerta para vincular.")
                    messagebox.showinfo("Vinculación de Playit", f"Abre el enlace en tu navegador:\n\n{payload}")
                    
                elif event_type == 'connected':
                    self.lbl_status.configure(text="🟢 Conectado y Activo", text_color="#98C379")
                    self.lbl_info.configure(text="Tráfico de red enrutado.")
                    self.txt_ip.configure(state="normal")
                    self.txt_ip.delete(0, tk.END)
                    self.txt_ip.insert(0, payload)
                    self.txt_ip.configure(state="disabled")
                    self.btn_copy.configure(state="normal")
                    # Botón rojo para detener
                    self.btn_toggle.configure(text="⏹ Detener Motor", fg_color="#E06C75", hover_color="#BE5046")
                    self._is_running = True
                    
                elif event_type == 'error':
                    self.lbl_status.configure(text="🔴 Error Crítico", text_color="#E06C75")
                    self.lbl_info.configure(text=str(payload)[:50] + "...")
                    # Restaurar botón azul
                    self.btn_toggle.configure(text="▶ Iniciar Motor", fg_color=["#3B8ED0", "#1F6AA5"])
                    self._is_running = False
                    messagebox.showerror("Error Severo", str(payload))
                    
                elif event_type == 'stopped':
                    self.lbl_status.configure(text="⚫ Apagado", text_color="gray")
                    self.lbl_info.configure(text="Motor detenido y recursos liberados.")
                    self.txt_ip.configure(state="normal")
                    self.txt_ip.delete(0, tk.END)
                    self.txt_ip.configure(state="disabled")
                    self.btn_copy.configure(state="disabled")
                    self.btn_toggle.configure(text="▶ Iniciar Motor", fg_color=["#3B8ED0", "#1F6AA5"])
                    self._is_running = False
                    
                self.event_queue.task_done()
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self._check_event_queue)

    def _toggle_engine(self) -> None:
        if not self._is_running:
            self.btn_toggle.configure(text="⏳ Arrancando Backend...")
            try:
                self.engine.start()
                self._is_running = True
            except Exception as e:
                messagebox.showerror("Error Severo", str(e))
                self.btn_toggle.configure(text="▶ Iniciar Motor")
                self._is_running = False
        else:
            self.btn_toggle.configure(text="⏳ Deteniendo...", state="disabled")
            self.engine.stop()
            self.btn_toggle.configure(state="normal")

    def _copy_ip(self) -> None:
        ip = self.txt_ip.get()
        if ip:
            self.root.clipboard_clear()
            self.root.clipboard_append(ip)
            self.root.update()
            messagebox.showinfo("Copiado", "¡IP Pública copiada al portapapeles!")

    def _on_closing(self) -> None:
        """Teardown reactivo sincronizado con la cruz superior."""
        if self._is_running:
            if messagebox.askokcancel("Cerrar Micro-Host", "¿Deseas apagar el motor y detener la aplicación?"):
                self.engine.stop()
                self.root.destroy()
        else:
            self.root.destroy()

    def start(self) -> None:
        """Lanza el Mainloop de CustomTkinter."""
        self.root.mainloop()
