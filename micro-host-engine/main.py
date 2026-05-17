import sys
import time
import signal
import argparse
from typing import Optional

from core.engine import Engine
from exceptions import EngineError

# Retención global de la instancia para permitir apagado atómico en callbacks
_engine_instance: Optional[Engine] = None

def handle_signal(signum: int, frame: object) -> None:
    """
    Callback asíncrono para capturar señales del sistema operativo (Ctrl+C, SIGTERM)
    y enrutarlas hacia una limpieza estructural profunda.
    """
    print(f"\n[System] Señal de terminación capturada ({signum}). Apagando orquestador de forma segura...")
    if _engine_instance:
        _engine_instance.stop()
    sys.exit(0)

def main() -> None:
    global _engine_instance
    
    # Mapeo estricto de señales (Anti-Zombies a nivel OS)
    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)
    
    parser = argparse.ArgumentParser(
        description="micro-host-engine: Orquestador ZBB Multiplataforma Independiente"
    )
    parser.add_argument("--port", type=int, required=True, help="Puerto local dinámico a exponer")
    parser.add_argument("--protocol", type=str, default="tcp", choices=["tcp", "udp"], help="Protocolo de red")
    parser.add_argument("--app", type=str, nargs='+', required=True, help="Comando completo (Ej: --app java -jar servidor.jar)")
    
    args = parser.parse_args()
    
    try:
        # Instanciación y ocultamiento de la complejidad en el Facade
        _engine_instance = Engine(
            local_port=args.port,
            protocol=args.protocol,
            app_command=args.app
        )
        
        print(f"[Main] Inicializando motor agnóstico sobre el puerto local {args.port}...")
        _engine_instance.start()
        
        # Retención del hilo principal (--headless mode default)
        while True:
            time.sleep(1)
            
    except EngineError as e:
        print(f"\n[Main] Aborto crítico provocado por el motor: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[Main] Fallo imprevisto no controlado: {e}")
        if _engine_instance:
            _engine_instance.stop()
        sys.exit(1)

if __name__ == "__main__":
    main()
