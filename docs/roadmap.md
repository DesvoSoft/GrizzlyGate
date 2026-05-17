# Roadmap y Fases de Desarrollo: micro-host-engine

## ✅ Fase 1: Cimientos Arquitectónicos (Completada)
- [x] Configuración centralizada de rutas dinámicas por puerto (`config.py`).
- [x] Excepciones base tipadas (`exceptions.py`).
- [x] Sistema de eventos EventBus (`core/event_bus.py`).
- [x] Mapeo de plataforma OS/Arch (`core/platform_detector.py`).
- [x] Mecanismo Lockfile Multi-instancia Anti-Stale (`core/single_instance.py`).
- [x] Módulo AppLauncher para IPC activa/pasiva e Inyección de Env (`core/app_launcher.py`).

## ✅ Fase 2: Aislamiento del Entorno Java (Completada)
- [x] Implementar `core/java_installer.py`.
  - [x] Consumo de la API Adoptium V3 para JDK 21.
  - [x] Descarga asíncrona (Stream) usando `requests`.
  - [x] Descompresión silenciosa vía `tarfile`/`zipfile` hacia `.runtime/jdk/`.
  - [x] Validación del ejecutable extraído mediante subproceso `java -version`.

## ✅ Fase 3: Gestión de Red y Túneles (Completada)
- [x] Implementar `core/tunnel_manager.py`.
  - [x] Descarga dinámica del binario `playit-agent`.
  - [x] Inicialización usando configuración `.toml` dinámica por puerto para multi-instancia.
  - [x] Bucle de monitoreo asíncrono para parsear (Regex) `stdout` y emitir `TUNNEL_CONNECTED` o `TUNNEL_CLAIM_REQUIRED`.

## ✅ Fase 4: Fachada del Motor e Integración (Completada)
- [x] Crear `core/engine.py` como Facade unificada para la inicialización secuencial (SingleInstance -> Java -> Playit -> AppLauncher).
- [x] Capturar manejo de señales globales (SIGINT/SIGTERM) en el orquestador principal.

## ⏳ Fase 5: Interfaces de Usuario y Compilación (Pendiente)
- [ ] Crear `interfaces/cli.py`: Interfaz animada en terminal (--headless).
- [ ] Crear `interfaces/gui.py`: Ventana tkinter minimalist con bucle `queue.Queue` Thread-Safe.
- [ ] Integración final en `main.py` con `argparse`.
