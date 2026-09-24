from fastapi import APIRouter
from core.schemas import BaseResponse

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/login", response_model=BaseResponse[dict])
async def login():
    token_data = {
        "access_token": "seu_token_jwt_aqui",
        "token_type": "bearer"
    }
    
    return BaseResponse(
        success=True,
        data=token_data,
        message="Login realizado com sucesso"
    )