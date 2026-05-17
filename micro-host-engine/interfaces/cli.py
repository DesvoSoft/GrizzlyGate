import sys
import time
import signal
import threading
from typing import Optional

from core.engine import Engine
from core.event_bus import bus, ENGINE_START, ENGINE_ERROR, ENGINE_STOPPED
from core.event_bus import JDK_CHECKING, JDK_DOWNLOADING, JDK_READY
from core.event_bus import TUNNEL_STARTING, TUNNEL_CONNECTED, TUNNEL_CLAIM_REQUIRED, TUNNEL_STOPPED

class HeadlessCLI:
    """
    Interfaz animada de terminal para micro-host-engine (--headless).
    Decoplada totalmente del Core mediante suscripción de eventos pasiva.
    """
    
    def __init__(self, engine: Engine):
        self.engine: Engine = engine
        self._spinning: bool = False
        self._spin_thread: Optional[threading.Thread] = None
        self._current_message: str = "Iniciando Motor..."
        
        # Suscripción estricta al EventBus
        bus.subscribe(ENGINE_START, lambda: self._update_msg("Iniciando Motor..."))
        bus.subscribe(JDK_CHECKING, lambda: self._update_msg("Verificando JDK local..."))
        bus.subscribe(JDK_DOWNLOADING, lambda: self._update_msg("Descargando JDK 21 LTS..."))
        bus.subscribe(JDK_READY, lambda java_path: self._update_msg("JDK Preparado."))
        bus.subscribe(TUNNEL_STARTING, lambda: self._update_msg("Preparando túnel playit.gg..."))
        bus.subscribe(TUNNEL_CLAIM_REQUIRED, self._on_claim)
        bus.subscribe(TUNNEL_CONNECTED, self._on_connected)
        bus.subscribe(ENGINE_ERROR, self._on_error)
        bus.subscribe(ENGINE_STOPPED, self._on_stopped)
        
    def _spinner_loop(self) -> None:
        """Hilo animador que repinta la línea de la consola."""
        chars = ['|', '/', '-', '\\']
        idx = 0
        while self._spinning:
            sys.stdout.write(f"\r[{chars[idx]}] {self._current_message}")
            sys.stdout.flush()
            idx = (idx + 1) % len(chars)
            time.sleep(0.1)
            
    def _update_msg(self, msg: str) -> None:
        self._current_message = msg

    def _on_claim(self, claim_link: str) -> None:
        self._spinning = False
        if self._spin_thread:
            self._spin_thread.join()
        sys.stdout.write(f"\r[!] ACCIÓN REQUERIDA: Visita este enlace para vincular el túnel:\n    {claim_link}\n")
        sys.stdout.flush()

    def _on_connected(self, public_address: str) -> None:
        """Dibuja el panel ASCII estático y robusto al recibir conectividad."""
        self._spinning = False
        if self._spin_thread:
            self._spin_thread.join()
        
        pid = self.engine.launcher.process.pid if self.engine.launcher and self.engine.launcher.process else "N/A"
        
        # Panel Estático ASCII
        sys.stdout.write("\r" + " " * 80 + "\r")  # Limpiar la línea animada
        print("=" * 50)
        print(" 🟢 MICRO-HOST-ENGINE ACTIVO")
        print("=" * 50)
        print(f" [ESTADO]:         Conectado y Desplegado")
        print(f" [IP PÚBLICA]:     {public_address}")
        print(f" [PUERTO LOCAL]:   {self.engine.local_port}")
        print(f" [PROCESO CLIENTE]: PID {pid}")
        print("=" * 50)
        print(" Presiona Ctrl+C para apagar limpiamente.\n")

    def _on_error(self, error: str) -> None:
        self._spinning = False
        sys.stdout.write(f"\r[❌] ERROR CRÍTICO: {error}\n")
        sys.stdout.flush()

    def _on_stopped(self) -> None:
        self._spinning = False
        sys.stdout.write("\r[❌] Motor apagado correctamente.\n")
        sys.stdout.flush()

    def start(self) -> None:
        """Inicia el motor y orquesta la animación reteniendo el hilo principal."""
        # Interceptación de señales del sistema para el modo Headless
        signal.signal(signal.SIGINT, self._handle_exit)
        signal.signal(signal.SIGTERM, self._handle_exit)
        
        self._spinning = True
        self._spin_thread = threading.Thread(target=self._spinner_loop, daemon=True)
        self._spin_thread.start()
        
        try:
            self.engine.start()
            # Bucle infinito para retener la terminal abierta hasta recibir señal
            while True:
                time.sleep(1)
        except Exception:
            self._handle_exit(None, None)

    def _handle_exit(self, signum: object, frame: object) -> None:
        """Captura Ctrl+C e invoca el Teardown LIFO de forma limpia."""
        if self._spinning:
            self._spinning = False
            if self._spin_thread:
                self._spin_thread.join()
        print("\n[CLI] Interrupción capturada. Desmantelando recursos de forma segura...")
        self.engine.stop()
        sys.exit(0)
