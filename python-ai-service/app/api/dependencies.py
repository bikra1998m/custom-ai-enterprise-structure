"""
FastAPI dependencies
"""
from fastapi import Request, Depends
from app.services.model_loader import ModelLoader


async def get_model_loader(request: Request) -> ModelLoader:
    """Get model loader from app state"""
    return request.app.state.model_loader