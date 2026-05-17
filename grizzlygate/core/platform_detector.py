import sys
import platform
from typing import Tuple

from exceptions import PlatformNotSupportedError

def get_os_and_arch() -> Tuple[str, str]:
    """
    Resuelve el SO y la arquitectura actual usando librerías nativas ligeras.
    Devuelve una tupla (os_name, arch_name) normalizada y lista para 
    API de Adoptium y descargas de playit.gg.
    """
    os_name = sys.platform.lower()
    
    if os_name.startswith("win"):
        normalized_os = "windows"
    elif os_name.startswith("linux"):
        normalized_os = "linux"
    elif os_name.startswith("darwin"):
        normalized_os = "mac"
    else:
        raise PlatformNotSupportedError(f"Sistema Operativo no soportado: {os_name}")

    machine = platform.machine().lower()
    
    # Normalización estricta de arquitecturas
    if machine in ["amd64", "x86_64", "x64"]:
        normalized_arch = "x64"
    elif machine in ["arm64", "aarch64"]:
        normalized_arch = "aarch64"
    elif machine in ["armv7l", "arm32", "arm"]:
        normalized_arch = "arm"
    else:
        raise PlatformNotSupportedError(f"Arquitectura no soportada: {machine}")

    return normalized_os, normalized_arch

def get_adoptium_api_url() -> str:
    """Devuelve la URL dinámica de la API de Adoptium para JDK 21."""
    os_name, arch = get_os_and_arch()
    return f"https://api.adoptium.net/v3/assets/latest/21/hotspot?os={os_name}&architecture={arch}&image_type=jdk"

def get_playit_download_url() -> str:
    """Devuelve la URL directa del release oficial de playit-agent."""
    os_name, arch = get_os_and_arch()
    
    # Mapeo oficial de playit-agent releases
    if os_name == "windows" and arch == "x64":
        return "https://github.com/playit-cloud/playit-agent/releases/latest/download/playit-win_64.exe"
    
    elif os_name == "linux":
        if arch == "x64":
            return "https://github.com/playit-cloud/playit-agent/releases/latest/download/playit-linux_64"
        elif arch == "aarch64":
            return "https://github.com/playit-cloud/playit-agent/releases/latest/download/playit-linux_aarch64"
        elif arch == "arm":
            return "https://github.com/playit-cloud/playit-agent/releases/latest/download/playit-linux_armv7"
            
    elif os_name == "mac" and arch in ["x64", "aarch64"]:
        # macOS universal/darwin fallback
        return "https://github.com/playit-cloud/playit-agent/releases/latest/download/playit-darwin_64"

    raise PlatformNotSupportedError(f"playit.gg no provee un binario oficial para {os_name}-{arch}")

def get_java_executable_name() -> str:
    """Resuelve el nombre del ejecutable de java con extensión correcta."""
    os_name, _ = get_os_and_arch()
    return "java.exe" if os_name == "windows" else "java"
