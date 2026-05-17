import sys
import shlex
import argparse
from typing import Optional

from core.engine import Engine
from exceptions import EngineError

def main() -> None:
    """
    Entrypoint orquestador principal. Parsea los argumentos y 
    determina la interfaz (GUI Thread-Safe o CLI Headless) a lanzar.
    """
    parser = argparse.ArgumentParser(
        description="micro-host-engine: Orquestador ZBB Multiplataforma Independiente"
    )
    parser.add_argument("--port", type=int, required=True, help="Puerto local dinámico a exponer")
    parser.add_argument("--protocol", type=str, default="tcp", choices=["tcp", "udp"], help="Protocolo de red")
    parser.add_argument("--cmd", type=str, required=True, help="Comando de la aplicación (Ej: 'java -jar servidor.jar')")
    
    # Grupo mutuamente excluyente para definir la capa de presentación
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--headless", action="store_true", help="Inicia la interfaz de línea de comandos animada")
    group.add_argument("--gui", action="store_true", help="Inicia la interfaz gráfica de usuario minimalista")
    
    args = parser.parse_args()
    
    # Transformación del string a Lista estricta (shell=False safe)
    try:
        app_command = shlex.split(args.cmd)
    except ValueError as e:
        print(f"[Main] Error parseando el comando --cmd: {e}")
        sys.exit(1)
    
    try:
        # Instanciación y ocultamiento de la complejidad en el Facade
        engine_instance = Engine(
            local_port=args.port,
            protocol=args.protocol,
            app_command=app_command
        )
        
        # Inyección de Dependencias a la Capa de Presentación
        if args.headless:
            from interfaces.cli import HeadlessCLI
            print(f"[Main] Interfaz Headless seleccionada sobre el puerto {args.port}.")
            cli = HeadlessCLI(engine_instance)
            cli.start()
        else:
            # Por defecto (o si pasa explícito --gui) levanta Tkinter
            from interfaces.gui import EngineGUI
            print(f"[Main] Interfaz GUI (Tkinter) seleccionada sobre el puerto {args.port}.")
            gui = EngineGUI(engine_instance)
            gui.start()
            
    except EngineError as e:
        print(f"\n[Main] Aborto crítico provocado por el motor: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[Main] Fallo imprevisto no controlado en el orquestador general: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
