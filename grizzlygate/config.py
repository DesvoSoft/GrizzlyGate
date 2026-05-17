from pathlib import Path

# Directorio raíz del proyecto (donde se ubica este archivo config.py)
ROOT_DIR = Path(__file__).resolve().parent

# Directorios de datos y estado
DATA_DIR = ROOT_DIR / ".data"
BIN_DIR = DATA_DIR / "bin"
RUNTIME_DIR = DATA_DIR / "runtime"
CONFIG_DIR = DATA_DIR / "config"

# Subdirectorios específicos
PLAYIT_DIR = BIN_DIR / "playit"
JDK_DIR = RUNTIME_DIR / "jdk"

# Asegurar que los directorios base existan al cargar la configuración
def _ensure_directories() -> None:
    for directory in [BIN_DIR, RUNTIME_DIR, CONFIG_DIR, PLAYIT_DIR, JDK_DIR]:
        directory.mkdir(parents=True, exist_ok=True)

_ensure_directories()

def get_lock_path(port: int) -> Path:
    """Devuelve la ruta del archivo de bloqueo para un puerto específico."""
    return CONFIG_DIR / f"engine_{port}.lock"

def get_toml_path(port: int) -> Path:
    """Devuelve la ruta del archivo de configuración playit para un puerto específico."""
    return CONFIG_DIR / f"playit_{port}.toml"

def get_session_path(port: int) -> Path:
    """Devuelve la ruta del archivo JSON de sesión para un puerto específico."""
    return RUNTIME_DIR / f"session_{port}.json"

# Constantes de red
DEFAULT_PLAYIT_API = "https://playit.gg/api"
