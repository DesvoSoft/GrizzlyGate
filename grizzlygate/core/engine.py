import os
from typing import List, Optional
from pathlib import Path

import config
from core.event_bus import bus, TUNNEL_CONNECTED, ENGINE_START, ENGINE_STOPPED, ENGINE_ERROR
from core.single_instance import SingleInstanceLock
from core.java_installer import JavaInstaller
from core.tunnel_manager import TunnelManager
from core.app_launcher import AppLauncher

class Engine:
    """
    Fachada principal (Facade) que orquesta el ciclo de vida completo de la
    aplicación local, el entorno Java y el túnel de playit.gg bajo estricto
    aislamiento de puerto y tolerancia a fallos.
    """
    def __init__(self, local_port: int, protocol: str, app_command: List[str]):
        """
        Inicializa la orquestación.
        
        Args:
            local_port: Puerto local a exponer al mundo.
            protocol: Protocolo de red ("tcp" o "udp").
            app_command: Comando de la aplicación cliente (ej. ['java', '-jar', 'app.jar']).
        """
        self.local_port: int = local_port
        self.protocol: str = protocol
        self.app_command: List[str] = app_command
        
        self.lock: Optional[SingleInstanceLock] = None
        self.tunnel: Optional[TunnelManager] = None
        self.launcher: Optional[AppLauncher] = None
        
        self._java_path: Optional[Path] = None
        
        # Orquestación Reactiva: Registro de eventos de reacción
        bus.subscribe(TUNNEL_CONNECTED, self._on_tunnel_connected)
        
    def _on_tunnel_connected(self, public_address: str) -> None:
        """
        Callback reactivo invocado cuando el túnel obtiene conectividad.
        Despliega la aplicación cliente inyectando los parámetros en red reales.
        """
        if not self.launcher:
            return
            
        try:
            # Separar IP y puerto de la cadena dinámica entregada por playit
            if ":" in public_address:
                parts = public_address.rsplit(":", 1)
                ip = parts[0]
                port = int(parts[1])
            else:
                ip = public_address
                port = 0
                
            # Interceptación de comando: Si se llama a 'java', forzamos el JDK local
            command_to_run = list(self.app_command)
            if command_to_run and command_to_run[0] == "java" and self._java_path:
                command_to_run[0] = str(self._java_path)
                
            self.launcher.launch(
                command=command_to_run,
                public_ip=ip,
                public_port=port,
                cwd=str(config.ROOT_DIR)
            )
        except Exception as e:
            print(f"[Engine] Error crítico reaccionando a TUNNEL_CONNECTED: {e}")
            self.stop()
            raise

    def start(self) -> None:
        """
        Inicia la secuencia de orquestación de forma segura.
        Aplica Rollback ante cualquier fallo en cadena antes de conectar el túnel.
        """
        bus.emit(ENGINE_START)
        try:
            # 1. Prevención de Colisiones (Lockfile Multi-Instancia)
            self.lock = SingleInstanceLock(self.local_port)
            self.lock.acquire()
            
            # 2. Aseguramiento del Entorno Java (Cero Globales)
            installer = JavaInstaller()
            self._java_path = installer.ensure_java()
            
            # 3. Preparar Lanzador (Inactivo, a la espera del evento)
            self.launcher = AppLauncher(self.local_port)
            
            # 4. Iniciar Túnel Playit (Asíncrono y resiliente)
            self.tunnel = TunnelManager(self.local_port, self.protocol)
            self.tunnel.start()
            
        except Exception as e:
            bus.emit(ENGINE_ERROR, error=str(e))
            print(f"[Engine] Rollback activado debido a fallo en inicialización: {e}")
            self.stop()  # Rollback inmediato y profundo
            raise

    def stop(self) -> None:
        """
        Realiza un apagado seguro y estructurado en cascada estricta
        (Teardown LIFO / Anti-Zombies) para liberar recursos ordenadamente.
        """
        print(f"\n[Engine] Iniciando secuencia de apagado (Teardown LIFO) para puerto {self.local_port}...")
        
        # 1. Detener aplicación cliente lanzada (Graceful Shutdown/Kill)
        if self.launcher:
            self.launcher.stop()
            
        # 2. Detener agente de túnel (terminar proceso y matar hilo daemon)
        if self.tunnel:
            self.tunnel.stop()
            
        # 3. Eliminar sesión atómicamente si existe (Evitar IPC stale)
        session_file = config.get_session_path(self.local_port)
        if session_file.exists():
            try:
                os.remove(session_file)
            except OSError:
                pass
                
        # 4. Liberar Lockfile
        if self.lock:
            self.lock.release()
            
        # 5. Desuscribir Eventos para prevenir Fugas de Memoria en reinicios
        bus.unsubscribe(TUNNEL_CONNECTED, self._on_tunnel_connected)
            
        bus.emit(ENGINE_STOPPED)
        print("[Engine] Apagado completo, limpio y seguro. (Zero Zombies)")
