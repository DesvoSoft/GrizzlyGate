from typing import Callable, Dict, List, Any

# Definición centralizada de eventos del sistema
ENGINE_START = "ENGINE_START"
ENGINE_STOPPED = "ENGINE_STOPPED"
ENGINE_ERROR = "ENGINE_ERROR"

JDK_CHECKING = "JDK_CHECKING"
JDK_DOWNLOADING = "JDK_DOWNLOADING"
JDK_READY = "JDK_READY"

TUNNEL_STARTING = "TUNNEL_STARTING"
TUNNEL_CLAIM_REQUIRED = "TUNNEL_CLAIM_REQUIRED"
TUNNEL_CONNECTED = "TUNNEL_CONNECTED"
TUNNEL_STOPPED = "TUNNEL_STOPPED"

class EventBus:
    """
    Sistema de eventos asíncrono/desacoplado basado en suscripción pura.
    
    Nota de Hilos (Thread-Safety):
    Los callbacks registrados se ejecutan en el contexto del hilo que llama a `emit()`.
    Si un evento se emite desde un hilo secundario (ej. Tunnel Manager), los callbacks
    de UI (GUI/Tkinter) no deben actualizar componentes visuales directamente, sino 
    empujar el evento a una cola segura (queue.Queue).
    """
    def __init__(self):
        self._subscribers: Dict[str, List[Callable[..., None]]] = {}

    def subscribe(self, event_type: str, callback: Callable[..., None]) -> None:
        """Registra un callback para un tipo de evento específico."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        if callback not in self._subscribers[event_type]:
            self._subscribers[event_type].append(callback)

    def unsubscribe(self, event_type: str, callback: Callable[..., None]) -> None:
        """Elimina un callback previamente registrado."""
        if event_type in self._subscribers:
            try:
                self._subscribers[event_type].remove(callback)
            except ValueError:
                pass

    def emit(self, event_type: str, **kwargs: Any) -> None:
        """
        Notifica a todos los suscriptores sobre la ocurrencia de un evento.
        Se atrapan excepciones individuales para asegurar que un fallo en un
        receptor no rompa la propagación a los demás o al motor.
        """
        if event_type in self._subscribers:
            for callback in self._subscribers[event_type]:
                try:
                    callback(**kwargs)
                except Exception as e:
                    print(f"[EventBus] Error aislado en callback de evento '{event_type}': {e}")

# Instancia global del bus de eventos para todo el módulo
bus = EventBus()
