from app.core.exceptions import AppError, ExternalServiceError


class LLMNotConfiguredError(AppError):
    status_code = 503
    code = "AI_NOT_CONFIGURED"
    default_message = "The AI assistant is not configured on this server"


class LLMUnavailableError(ExternalServiceError):
    default_message = "The AI assistant is not responding. Please try again."


class LLMBlockedError(AppError):
    status_code = 422
    code = "AI_REQUEST_BLOCKED"
    default_message = "The AI assistant cannot answer this request"
