import os
import json
import urllib.request
import urllib.error
import zipfile
import tarfile
import subprocess
import shutil
from pathlib import Path
from typing import Optional

import config
from exceptions import JavaInstallationError
from core.platform_detector import get_adoptium_api_url, get_java_executable_name, get_os_and_arch
from core.event_bus import bus, JDK_CHECKING, JDK_DOWNLOADING, JDK_READY

class JavaInstaller:
    """
    Gestor del ciclo de vida del Java Runtime Environment (JDK 21 LTS).
    Descarga, aísla y verifica el binario sin ensuciar el sistema anfitrión.
    """
    def __init__(self):
        self.jdk_dir: Path = config.JDK_DIR
        self.java_executable: str = get_java_executable_name()

    def get_java_path(self) -> Optional[Path]:
        """
        Busca recursivamente el ejecutable de java dentro del directorio aislado.
        Esto soluciona el problema de carpetas dinámicas de Adoptium (ej. jdk-21.0.2+13).
        
        Returns:
            Path al binario ejecutable si existe, None en caso contrario.
        """
        if not self.jdk_dir.exists():
            return None
            
        for path in self.jdk_dir.rglob(self.java_executable):
            if path.is_file() and path.parent.name == "bin":
                return path
        return None

    def validate_java(self, java_path: Path) -> bool:
        """
        Valida fehacientemente que el ejecutable funcione realizando una
        ejecución real en un subproceso estricto.
        
        Args:
            java_path: Ruta al ejecutable de Java.
            
        Returns:
            True si el proceso responde con exit code 0, False de lo contrario.
        """
        try:
            result = subprocess.run(
                [str(java_path), "-version"],
                capture_output=True,
                text=True,
                shell=False
            )
            return result.returncode == 0
        except Exception as e:
            print(f"[JavaInstaller] Fallo al validar java: {e}")
            return False

    def ensure_java(self) -> Path:
        """
        Punto de entrada principal. Verifica la disponibilidad del JDK 21.
        Si no existe o es corrupto, lo descarga y lo extrae.
        
        Returns:
            Path al ejecutable validado.
            
        Raises:
            JavaInstallationError: Si falla la descarga o validación.
        """
        bus.emit(JDK_CHECKING)
        current_path = self.get_java_path()
        
        if current_path and self.validate_java(current_path):
            bus.emit(JDK_READY, java_path=current_path)
            return current_path
            
        return self._download_and_extract()

    def _download_and_extract(self) -> Path:
        """Descarga usando Streams y extrae corrigiendo permisos."""
        bus.emit(JDK_DOWNLOADING)
        api_url = get_adoptium_api_url()
        
        try:
            # Petición a la API de Adoptium
            req = urllib.request.Request(api_url, headers={'User-Agent': 'micro-host-engine'})
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode('utf-8'))
                
            if not data:
                raise JavaInstallationError("La API de Adoptium devolvió una lista vacía.")
                
            asset = data[0]['binary']['package']
            download_url = asset['link']
            filename = asset['name']
            download_path = self.jdk_dir / filename
            
            # Limpieza previa del directorio para evitar colisiones
            if self.jdk_dir.exists():
                shutil.rmtree(self.jdk_dir, ignore_errors=True)
            self.jdk_dir.mkdir(parents=True, exist_ok=True)
            
            # Descarga en chunks (Stream) para evitar desbordar RAM
            print(f"[JavaInstaller] Descargando JDK desde {download_url}...")
            req_download = urllib.request.Request(download_url, headers={'User-Agent': 'micro-host-engine'})
            with urllib.request.urlopen(req_download) as response, open(download_path, 'wb') as out_file:
                shutil.copyfileobj(response, out_file)
                
            # Extracción
            print("[JavaInstaller] Descomprimiendo JDK...")
            if filename.endswith(".zip"):
                with zipfile.ZipFile(download_path, 'r') as zip_ref:
                    zip_ref.extractall(self.jdk_dir)
            elif filename.endswith(".tar.gz"):
                with tarfile.open(download_path, 'r:gz') as tar_ref:
                    tar_ref.extractall(self.jdk_dir)
            else:
                raise JavaInstallationError(f"Formato de archivo desconocido: {filename}")
                
            download_path.unlink()
            
            # Resolución dinámica
            java_path = self.get_java_path()
            if not java_path:
                raise JavaInstallationError("No se encontró el binario de java tras extraer.")
                
            # Corrección obligatoria de permisos POSIX
            os_name, _ = get_os_and_arch()
            if os_name != "windows":
                try:
                    java_path.chmod(0o755)
                except OSError as e:
                    print(f"[JavaInstaller] Advertencia al aplicar chmod: {e}")
                
            # Validación Final
            if not self.validate_java(java_path):
                raise JavaInstallationError("La validación de Java falló tras la instalación. Archivo corrupto.")
                
            bus.emit(JDK_READY, java_path=java_path)
            return java_path
            
        except urllib.error.URLError as e:
            raise JavaInstallationError(f"Error de red contactando API/Descarga: {e}")
        except Exception as e:
            raise JavaInstallationError(f"Fallo crítico durante instalación del JDK: {e}")
