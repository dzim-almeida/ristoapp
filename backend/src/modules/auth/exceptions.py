from core.exceptions import AppException


class InvalidCredentialsException(AppException):

    def __init__(self, message: str = "Credenciais inválidas", status_code: int = 401):
        super().__init__(message=message, status_code=status_code)

class UserNotFoundException(AppException):

    def __init__(self, message: str = "Usuário não encontrado", status_code: int = 404):
        super().__init__(message=message, status_code=status_code)