from contextlib import asynccontextmanager
import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.database import init_db
from backend.app.core.exceptions import DecentralIDException
from backend.app.middleware.correlation import CorrelationIdMiddleware
from backend.app.middleware.exceptions import decentralid_exception_handler, generic_exception_handler
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.blockchain import router as blockchain_router
from backend.app.api.routes.authentication import router as authentication_router
from backend.app.api.routes.organizations import router as organizations_router
from backend.app.api.routes.users import router as users_router
from backend.app.api.routes.credentials import router as credentials_router
from backend.app.api.routes.verification import router as verification_router
from backend.app.api.routes.credential_lifecycle import router as lifecycle_router
from backend.app.api.routes.intelligence import router as intelligence_router
from backend.app.api.routes.developer_api import router as developer_api_router
from backend.app.api.routes.webhooks import router as webhooks_router
from backend.app.api.routes.analytics import router as analytics_router
from backend.app.api.routes.interoperability import router as interoperability_router
from backend.app.api.routes.governance import router as governance_router
from backend.app.api.routes.offline import router as offline_router
from backend.app.api.routes.integrations import router as integrations_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    await init_db()

    # Auto-seed demo data if enabled (ideal for Render free tier ephemeral instances)
    if os.getenv("AUTO_SEED", "false").lower() in ("true", "1", "yes"):
        try:
            from backend.app.core.database import AsyncSessionLocal
            from backend.app.models.organization import Organization
            from sqlalchemy import select
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(Organization).limit(1))
                org = result.scalars().first()
                if not org:
                    from backend.app.core.logging import logger
                    logger.info("Empty database detected with AUTO_SEED enabled. Seeding demo data...")
                    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
                    if project_root not in sys.path:
                        sys.path.insert(0, project_root)
                    from scripts.seed_demo_data import seed
                    await seed()
                    logger.info("Demo data seeding completed successfully.")
        except Exception as e:
            from backend.app.core.logging import logger
            logger.warning(f"Auto-seeding encountered an issue: {e}")

    yield
    # Shutdown actions

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="DecentralID Verifiable Credential Infrastructure API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# Exception Handlers
app.add_exception_handler(DecentralIDException, decentralid_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Middlewares
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|.*\.onrender\.com)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health_router, prefix=settings.API_V1_STR)
app.include_router(blockchain_router, prefix=settings.API_V1_STR)
app.include_router(authentication_router, prefix=settings.API_V1_STR)
app.include_router(organizations_router, prefix=settings.API_V1_STR)
app.include_router(users_router, prefix=settings.API_V1_STR)
app.include_router(credentials_router, prefix=settings.API_V1_STR)
app.include_router(verification_router, prefix=settings.API_V1_STR)
app.include_router(lifecycle_router, prefix=settings.API_V1_STR)
app.include_router(intelligence_router, prefix=settings.API_V1_STR)
app.include_router(developer_api_router, prefix=settings.API_V1_STR)
app.include_router(webhooks_router, prefix=settings.API_V1_STR)
app.include_router(analytics_router, prefix=settings.API_V1_STR)
app.include_router(interoperability_router, prefix=settings.API_V1_STR)
app.include_router(governance_router, prefix=settings.API_V1_STR)
app.include_router(offline_router, prefix=settings.API_V1_STR)
app.include_router(integrations_router, prefix=settings.API_V1_STR)
