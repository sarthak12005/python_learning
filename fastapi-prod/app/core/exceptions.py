from fastapi import status

from app.common.messages import ErrorMessages


class AppException(Exception):
    """Base class for all application domain exceptions."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "APP_ERROR",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


# --- Reusable HTTP-mapped base exceptions ---


class NotFoundException(AppException):
    def __init__(self, message: str, error_code: str = "NOT_FOUND") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code=error_code,
        )


class ConflictException(AppException):
    def __init__(self, message: str, error_code: str = "CONFLICT") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code=error_code,
        )


class ForbiddenException(AppException):
    def __init__(self, message: str, error_code: str = "FORBIDDEN") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            error_code=error_code,
        )


class UnauthorizedException(AppException):
    def __init__(self, message: str, error_code: str = "UNAUTHORIZED") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code=error_code,
        )


# --- Feature-specific exceptions (add new ones here) ---


class UserAlreadyExistsError(ConflictException):
    def __init__(self, message: str = ErrorMessages.USER_ALREADY_EXISTS) -> None:
        super().__init__(message=message, error_code="USER_ALREADY_EXISTS")


class UserNotFoundError(NotFoundException):
    def __init__(self, message: str = ErrorMessages.USER_NOT_FOUND) -> None:
        super().__init__(message=message, error_code="USER_NOT_FOUND")


class PostNotFoundError(NotFoundException):
    def __init__(self, message: str = ErrorMessages.POST_NOT_FOUND) -> None:
        super().__init__(message=message, error_code="POST_NOT_FOUND")

class PostAlreadyExistsError(ConflictException):
    def __init__(self, message: str = ErrorMessages.POST_ALREADY_EXISTS) -> None:
        super().__init__(message=message, error_code="POST_ALREADY_EXISTS")


class PatientNotFoundError(NotFoundException):
    def __init__(self, message: str = ErrorMessages.PATIENT_NOT_FOUND) -> None:
        super().__init__(message=message, error_code="PATIENT_NOT_FOUND")


class InvalidCredentialsError(UnauthorizedException):
    def __init__(self, message: str = ErrorMessages.INVALID_CREDENTIALS) -> None:
        super().__init__(message=message, error_code="INVALID_CREDENTIALS")


class InvalidCredentialsError(UnauthorizedException):
    def __init__(self, message: str = ErrorMessages.INVALID_CREDENTIALS) -> None:
        super().__init__(message=message, error_code="INVALID_CREDENTIALS")