# Contexto del Proyecto: micro-host-engine

## Visión General
`micro-host-engine` es un framework de Python agnóstico, independiente y multiplataforma. Actúa como un orquestador que automatiza la preparación del entorno para aplicaciones locales (como juegos multijugador, servidores web, scripts, etc.), asegurando un entorno Java (JDK 21 LTS) aislado y levantando túneles inversos mediante `playit.gg` para la exposición en red dinámica de la aplicación.

## Arquitectura ZBB (ZeroBlockBridge) Aplicada
El diseño estructural del motor prioriza los siguientes pilares:
1. **Headless-First y Event-Driven:** Desacoplamiento total entre la lógica del núcleo (`core/`) y la interfaz visual o de comandos (`interfaces/`) mediante un `EventBus` sincrónico.
2. **Cero Dependencias Globales:** Todo binario y entorno de ejecución se guarda localmente en carpetas aisladas (`.data/.bin/`, `.data/.runtime/`).
3. **Multi-Instancia por Puertos:** Archivos de estado y configuración dinámicos (lockfiles, sesiones JSON, toml) ligados al puerto local.
4. **IPC Cruzada Segura:** Lanzamiento estricto de subprocesos (`shell=False`) inyectando variables de entorno seguras (`MICRO_PUBLIC_IP`, etc.) para que lenguajes externos interactúen pasivamente.
5. **Anti-Zombies:** Orquestación absoluta y terminación garantizada (SIGINT handling, `terminate`/`kill` escalonado) para la destrucción de procesos huérfanos.

## Estructura de Componentes Actual (Fase 1 completada)
- `config.py`: Definición dinámica de rutas y constantes.
- `exceptions.py`: Errores fuertemente tipados.
- `core/event_bus.py`: Suscripción y emisión de eventos asíncronos.
- `core/platform_detector.py`: Mapeo liviano del SO y arquitectura.
- `core/single_instance.py`: Gestión de Lockfiles por puerto.
- `core/app_launcher.py`: Orquestador IPC (Variables de Entorno + JSON session).
