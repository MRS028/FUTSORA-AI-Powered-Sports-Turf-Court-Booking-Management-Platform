from app.core.exceptions import AppError, ExternalServiceError


class EmbeddingNotConfiguredError(AppError):
    status_code = 503
    code = "EMBEDDING_NOT_CONFIGURED"
    default_message = "The knowledge base is not configured on this server"


class EmbeddingUnavailableError(ExternalServiceError):
    default_message = "The knowledge base is not responding. Please try again."
