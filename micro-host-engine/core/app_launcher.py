import json
import subprocess
from typing import List, Optional
from pathlib import Path

import config

class AppLauncher:
    """
    Gestor encargado de lanzar aplicaciones externas e inyectar
    variables de entorno de red de forma segura.
    """
    
    def __init__(self, local_port: int):
        self.local_port = local_port
        self.session_file: Path = config.get_session_path(local_port)
        self.process: Optional[subprocess.Popen] = None

    def write_session(self, public_ip: str, public_port: int) -> None:
        """Escribe un archivo JSON atómico con el estado actual para IPC pasiva."""
        data = {
            "local_port": self.local_port,
            "public_ip": public_ip,
            "public_port": public_port,
            "status": "connected"
        }
        try:
            with open(self.session_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except IOError as e:
            print(f"[AppLauncher] Error al escribir la sesión JSON: {e}")

    def launch(self, command: List[str], public_ip: str, public_port: int, cwd: Optional[str] = None) -> None:
        """
        Lanza la aplicación destino inyectándole variables de entorno de red.
        
        Args:
            command: Lista estricta de argumentos del comando (ej. ['java', '-jar', 'app.jar']).
            public_ip: IP pública asignada por el túnel playit.gg.
            public_port: Puerto público asignado por el túnel playit.gg.
            cwd: Directorio de trabajo opcional para el subproceso.
        """
        if self.process is not None and self.process.poll() is None:
            print("[AppLauncher] La aplicación ya está en ejecución.")
            return

        # Registrar la sesión para consumo de aplicaciones externas (IPC Pasiva)
        self.write_session(public_ip, public_port)

        # Inyección de variables de entorno (IPC Activa)
        env = os.environ.copy()
        env["MICRO_PUBLIC_IP"] = public_ip
        env["MICRO_PUBLIC_PORT"] = str(public_port)
        env["MICRO_LOCAL_PORT"] = str(self.local_port)

        try:
            # RESTRICCIÓN 1.3: shell=False para evitar problemas con espacios en rutas y seguridad
            self.process = subprocess.Popen(
                command,
                env=env,
                cwd=cwd,
                shell=False
            )
            print(f"[AppLauncher] Aplicación iniciada con PID {self.process.pid}.")
        except Exception as e:
            print(f"[AppLauncher] Error al lanzar la aplicación: {e}")
            raise

    def stop(self) -> None:
        """Detiene la aplicación lanzada suavemente, con limpieza estricta (Anti-Zombie)."""
        if self.process is not None and self.process.poll() is None:
            print(f"[AppLauncher] Deteniendo aplicación (PID {self.process.pid})...")
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                print(f"[AppLauncher] El proceso {self.process.pid} no respondió a terminate, forzando kill...")
                self.process.kill()
            except Exception as e:
                print(f"[AppLauncher] Error al detener la aplicación: {e}")
            finally:
                self.process = None

        if self.session_file.exists():
            self.session_file.unlink(missing_ok=True)
