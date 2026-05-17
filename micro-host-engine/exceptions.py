class EngineError(Exception):
    """Clase base para excepciones del micro-host-engine."""
    pass

class InstanceAlreadyRunningError(EngineError):
    """Lanzada cuando ya existe una instancia del motor en ejecución."""
    pass

class PlatformNotSupportedError(EngineError):
    """Lanzada cuando el SO o la arquitectura no son soportados."""
    pass

class JavaInstallationError(EngineError):
    """Lanzada cuando ocurre un error durante la descarga o validación del JDK."""
    pass

class TunnelError(EngineError):
    """Lanzada cuando hay un error gestionando el túnel playit."""
    pass
