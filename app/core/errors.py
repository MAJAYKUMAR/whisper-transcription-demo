"""Domain errors translated to clean JSON bodies by the API layer."""


class ServiceError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ModelNotLoadedError(ServiceError):
    status_code = 503
    code = "model_not_loaded"


class ServerBusyError(ServiceError):
    status_code = 503
    code = "server_busy"


class UnsupportedAudioError(ServiceError):
    status_code = 415
    code = "unsupported_audio"
