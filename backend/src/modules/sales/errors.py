# Error codes of the sales module. Codes are stable (the frontend relies on them); messages are
# shown to the end user, hence PT-BR. Each factory arrives with the spec that uses it (Sales 01 §6.4).
from fastapi import status  # noqa: F401

from src.core.errors import AppError, ConflictError, NotFoundError  # noqa: F401
