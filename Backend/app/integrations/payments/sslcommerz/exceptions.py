from app.core.exceptions import ExternalServiceError, PaymentError


class SSLCommerzUnavailableError(ExternalServiceError):
    default_message = "The payment gateway is not responding. Please try again."


class SSLCommerzRejectedError(PaymentError):
    default_message = "The payment gateway did not accept the request"


class PaymentNotConfiguredError(PaymentError):
    status_code = 503
    code = "PAYMENT_NOT_CONFIGURED"
    default_message = "Online payment is not configured on this server"
