import os
import re
import json
import time
import threading
import subprocess
import urllib.request
import shutil
from pathlib import Path
from typing import Optional

import config
from exceptions import TunnelError
from core.platform_detector import get_playit_download_url, get_os_and_arch
from core.event_bus import bus, TUNNEL_STARTING, TUNNEL_CLAIM_REQUIRED, TUNNEL_CONNECTED, TUNNEL_STOPPED

class TunnelManager:
    """
    Gestor del ciclo de vida del agente playit.gg. 
    Lanza subprocesos asíncronos y parsea la salida en tiempo real.
    """
    def __init__(self, local_port: int, protocol: str = "tcp"):
        self.local_port: int = local_port
        self.protocol: str = protocol
        self.playit_dir: Path = config.PLAYIT_DIR
        self.toml_path: Path = config.get_toml_path(local_port)
        self.session_path: Path = config.get_session_path(local_port)
        
        os_name, _ = get_os_and_arch()
        ext = ".exe" if os_name == "windows" else ""
        self.binary_path: Path = self.playit_dir / f"playit{ext}"
        
        self.process: Optional[subprocess.Popen] = None
        self._stop_event = threading.Event()
        self._monitor_thread: Optional[threading.Thread] = None
        
        # Caché de estado para evitar I/O thrashing en heartbeats
        self._last_claim_link: Optional[str] = None
        self._last_public_address: Optional[str] = None
        
        # Regex estrictas para parsear salida de Playit.gg
        self.claim_regex = re.compile(r"(https://playit\.gg/claim/[a-zA-Z0-9]+)")
        # Busca direcciones IPv4 con puerto o dominios provistos por playit.gg
        self.ip_port_regex = re.compile(r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}:\d+)")
        self.domain_regex = re.compile(r"([a-zA-Z0-9\-]+\.(?:at\.playit\.gg|playit\.gg|local)(?:\:\d+)?)")
        
    def ensure_binary(self) -> None:
        """Descarga el agente aislado en la primera ejecución y otorga permisos POSIX."""
        if self.binary_path.exists():
            return
            
        print("[TunnelManager] Descargando agente playit.gg...")
        url = get_playit_download_url()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'micro-host-engine'})
            with urllib.request.urlopen(req) as response, open(self.binary_path, 'wb') as out_file:
                shutil.copyfileobj(response, out_file)
                
            os_name, _ = get_os_and_arch()
            if os_name != "windows":
                self.binary_path.chmod(0o755)
        except Exception as e:
            raise TunnelError(f"Error descargando el agente playit: {e}")

    def update_session(self, claim_link: Optional[str] = None, public_address: Optional[str] = None) -> None:
        """Actualización atómica de la sesión JSON (IPC Pasiva)."""
        data = {
            "local_port": self.local_port,
            "protocol": self.protocol,
            "claim_link": claim_link,
            "public_address": public_address,
            "status": "connected" if public_address else "claim_required"
        }
        try:
            # Escritura atómica vía reemplazo de archivo .tmp
            temp_path = self.session_path.with_suffix('.tmp')
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
            temp_path.replace(self.session_path)
        except IOError as e:
            print(f"[TunnelManager] Error actualizando sesión JSON atómica: {e}")

    def start(self) -> None:
        """Inicializa el hilo secundario (Daemonic) con bucle de Backoff."""
        self.ensure_binary()
        self._stop_event.clear()
        self._monitor_thread = threading.Thread(target=self._run_loop, daemon=True)
        self._monitor_thread.start()

    def _run_loop(self) -> None:
        """Bucle estricto de reconexión y orquestación del proceso playit."""
        backoff = 1
        
        while not self._stop_event.is_set():
            bus.emit(TUNNEL_STARTING)
            try:
                # RESTRICCIÓN: shell=False e inyección de argumentos como Lista
                self.process = subprocess.Popen(
                    [
                        str(self.binary_path),
                        "--secret-path", str(self.toml_path)
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    shell=False
                )
                
                # Iterador bloqueante por línea optimizado
                for line in iter(self.process.stdout.readline, ''):
                    if self._stop_event.is_set():
                        break
                    self._parse_line(line)
                    
                self.process.wait()
                
                if self._stop_event.is_set():
                    break
                    
                if self.process.returncode != 0:
                    print(f"[TunnelManager] Proceso finalizado anormalmente (Code: {self.process.returncode}).")
                    
            except Exception as e:
                print(f"[TunnelManager] Colapso interno en subproceso: {e}")
                
            if not self._stop_event.is_set():
                print(f"[TunnelManager] Intentando reconexión en {backoff} segundos...")
                time.sleep(backoff)
                backoff = min(backoff * 2, 30)  # Límite del Backoff exponencial
            
        bus.emit(TUNNEL_STOPPED)

    def _parse_line(self, line: str) -> None:
        """Filtra ANSI y rastrea mediante Regex la salida viva."""
        # Limpieza estricta de códigos ANSI generados por playit CLI
        clean_line = re.sub(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])', '', line).strip()
        if not clean_line:
            return
            
        # 1. Búsqueda de link de autenticación
        claim_match = self.claim_regex.search(clean_line)
        if claim_match:
            claim_link = claim_match.group(1)
            if claim_link != self._last_claim_link:
                self._last_claim_link = claim_link
                self.update_session(claim_link=claim_link)
                bus.emit(TUNNEL_CLAIM_REQUIRED, claim_link=claim_link)
            return

        # 2. Búsqueda de IP pública asignada
        ip_match = self.ip_port_regex.search(clean_line)
        if ip_match:
            address = ip_match.group(1)
            if address != self._last_public_address:
                self._last_public_address = address
                self.update_session(public_address=address)
                bus.emit(TUNNEL_CONNECTED, public_address=address)
            return
            
        # 3. Fallback de dominio
        domain_match = self.domain_regex.search(clean_line)
        if domain_match and "playit.gg" in domain_match.group(1):
            address = domain_match.group(1)
            if address != self._last_public_address:
                self._last_public_address = address
                self.update_session(public_address=address)
                bus.emit(TUNNEL_CONNECTED, public_address=address)

    def stop(self) -> None:
        """Efectúa una detención limpia con Anti-Zombie Enforcement."""
        self._stop_event.set()
        
        if self.process and self.process.poll() is None:
            print(f"[TunnelManager] Deteniendo Playit (PID {self.process.pid})...")
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                print(f"[TunnelManager] Proceso no respondió, forzando kill...")
                self.process.kill()
            except Exception as e:
                print(f"[TunnelManager] Excepción al apagar agente: {e}")
            finally:
                self.process = None
        
        if self.session_path.exists():
            self.session_path.unlink(missing_ok=True)
            
        # Limpiar archivo temporal atómico si la escritura fue interrumpida
        tmp_path = self.session_path.with_suffix('.tmp')
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
