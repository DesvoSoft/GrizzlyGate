import os
import sys
from pathlib import Path

from exceptions import InstanceAlreadyRunningError
import config

def is_pid_alive(pid: int) -> bool:
    """Verifica si un PID está actualmente en ejecución."""
    if pid <= 0:
        return False
    
    if sys.platform == "win32":
        # En Windows usamos ctypes para verificar si el proceso existe
        import ctypes
        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_INFORMATION = 0x0400
        STILL_ACTIVE = 259
        
        process = kernel32.OpenProcess(PROCESS_QUERY_INFORMATION, False, pid)
        if process == 0:
            return False
        
        exit_code = ctypes.c_ulong()
        kernel32.GetExitCodeProcess(process, ctypes.byref(exit_code))
        kernel32.CloseHandle(process)
        return exit_code.value == STILL_ACTIVE
    else:
        # En sistemas POSIX (Linux/Mac) usamos kill(pid, 0)
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        else:
            return True

class SingleInstanceLock:
    """
    Implementa un mecanismo de Lockfile basado en PID para asegurar que 
    solo corra una instancia del motor a la vez por cada puerto local,
    limpiando locks obsoletos o corruptos.
    """
    def __init__(self, port: int):
        self.port = port
        self.lock_file: Path = config.get_lock_path(port)
        self.fd: int | None = None

    def acquire(self) -> None:
        """Adquiere el lock. Si no puede, lanza InstanceAlreadyRunningError."""
        try:
            # Intenta crear el archivo de forma atómica y exclusiva
            self.fd = os.open(str(self.lock_file), os.O_CREAT | os.O_EXCL | os.O_RDWR)
            # Si tiene éxito, escribimos nuestro PID
            os.write(self.fd, str(os.getpid()).encode("utf-8"))
        except FileExistsError:
            # El archivo ya existe, verificamos si el PID dentro está vivo (Stale Lock)
            try:
                with open(self.lock_file, "r") as f:
                    old_pid_str = f.read().strip()
                if old_pid_str.isdigit():
                    old_pid = int(old_pid_str)
                    if is_pid_alive(old_pid):
                        raise InstanceAlreadyRunningError(
                            f"Ya existe una instancia corriendo para el puerto {self.port} (PID {old_pid})"
                        )
                    else:
                        # Stale Lock detectado. Lo borramos e intentamos de nuevo recursivamente.
                        print(f"[SingleInstance] Stale lock detectado para puerto {self.port} (PID {old_pid} muerto). Limpiando...")
                        self.lock_file.unlink(missing_ok=True)
                        return self.acquire()
            except IOError as e:
                # Si falla leer el archivo, asumimos que otra instancia lo bloqueó
                raise InstanceAlreadyRunningError(f"El lockfile para el puerto {self.port} existe y no se pudo verificar: {e}")

    def release(self) -> None:
        """Libera el lock eliminando el archivo."""
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError as e:
                print(f"[SingleInstance] Error al cerrar FD para el puerto {self.port}: {e}")
            finally:
                self.fd = None
                
        self.lock_file.unlink(missing_ok=True)

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()
