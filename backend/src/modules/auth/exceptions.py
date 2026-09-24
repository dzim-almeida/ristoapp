from core.exceptions import AppException

class InvalidCredentialsException(AppException):
    def __init__(self, message: str = "Credenciais inválidas", status_code: int = 401):
        super().__init__(message=message, status_code=status_code)

class TokenExpiredException(AppException):
    def __init__(self, message: str = "Token expirado", status_code: int = 401):
        super().__init__(message=message, status_code=status_code)
        self.error_code = "TOKEN_EXPIRED"

class InvalidTokenException(AppException):
    def __init__(self, message: str = "Token inválido", status_code: int = 401):
        super().__init__(message=message, status_code=status_code)
        self.error_code = "INVALID_TOKEN"

class UserAlreadyExistsException(AppException):
    def __init__(self, message: str = "Usuário já existe", status_code: int = 400):
        super().__init__(message=message, status_code=status_code)
        self.error_code = "USER_ALREADY_EXISTS"
