from fastapi import APIRouter
from .auth import router as auth_router
from .users import router as users_router
from .certificates import router as certificates_router
from .organizations import router as organizations_router
from .billing import router as billing_router
from .reports import router as reports_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(certificates_router, prefix="/certificates", tags=["certificates"])
api_router.include_router(organizations_router, prefix="/organizations", tags=["organizations"])
api_router.include_router(billing_router, prefix="/billing", tags=["billing"])
api_router.include_router(reports_router, prefix="/reports", tags=["reports"])
