from fastapi import status

class AppException(Exception):
    def __init__(self, status_code: int = 500, message: str = "Erro interno do servidor"):
        self.status_code = status_code
        self.message = message
        self.error_code = "INTERNAL_SERVER_ERROR"

class ValidationError(AppException):
    def __init__(self, message: str = "Valor de Dados inválido", status_code: int = 400):
        super().__init__(message=message, status_code=status_code)
        self.error_code = "VALIDATION_ERROR"

class NotFoundException(AppException):
    def __init__(self, message: str = "Recurso não encontrado", status_code: int = 404):
        super().__init__(message=message, status_code=status_code)
        self.error_code = "NOT_FOUND"

class UnauthorizedException(AppException):
    def __init__(self, message: str = "Não autorizado", status_code: int = 401):
        super().__init__(message=message, status_code=status_code)
        self.error_code = "UNAUTHORIZED"

