import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.db.mongodb import connect_to_mongo, close_mongo_connection
from app.db.indexes import create_indexes
from app.db.seed import seed_database

# Import routers
from app.api.departments import router as departments_router
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.projects import router as projects_router
from app.api.teams import router as teams_router
from app.api.milestones import router as milestones_router
from app.api.tasks import router as tasks_router
from app.api.submissions import router as submissions_router
from app.api.reviews import router as reviews_router
from app.api.health import router as health_router
from app.api.contributions import router as contributions_router
from app.api.analytics import router as analytics_router
from app.api.notifications import router as notifications_router
from app.api.git_activity import router as git_router
from app.api.admin import router as admin_router
from app.api.reports import router as reports_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("ProjectPulse")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Initializing ProjectPulse Backend...")
    await connect_to_mongo()
    await create_indexes()
    # Auto-seed database if empty
    try:
        await seed_database(force_refresh=False)
    except Exception as e:
        logger.warning(f"Auto-seed exception: {e}")
    logger.info("ProjectPulse Backend is ready for academic operations.")
    yield
    # Shutdown
    logger.info("Shutting down ProjectPulse Backend...")
    await close_mongo_connection()

app = FastAPI(
    title="ProjectPulse API",
    description="Department Project Lifecycle & Student Contribution Management System for CSE/AIML",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins during development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Professional Error Handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "status_code": exc.status_code}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        loc = " -> ".join([str(l) for l in err["loc"]])
        errors.append(f"{loc}: {err['msg']}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation error", "errors": errors}
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled server error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred. Please try again or contact support."}
    )

# Register API Routers
v1 = settings.API_V1_STR
app.include_router(departments_router, prefix=v1)
app.include_router(auth_router, prefix=v1)
app.include_router(users_router, prefix=v1)
app.include_router(projects_router, prefix=v1)
app.include_router(teams_router, prefix=v1)
app.include_router(milestones_router, prefix=v1)
app.include_router(tasks_router, prefix=v1)
app.include_router(submissions_router, prefix=v1)
app.include_router(reviews_router, prefix=v1)
app.include_router(health_router, prefix=v1)
app.include_router(contributions_router, prefix=v1)
app.include_router(analytics_router, prefix=v1)
app.include_router(notifications_router, prefix=v1)
app.include_router(git_router, prefix=v1)
app.include_router(admin_router, prefix=v1)
app.include_router(reports_router, prefix=v1)

@app.get("/", tags=["Health"])
async def root():
    return {
        "name": "ProjectPulse API",
        "description": "Department Project Lifecycle & Student Contribution Management System",
        "version": "1.0.0",
        "status": "online",
        "documentation": "/docs"
    }

@app.get("/api/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "timestamp": "2026-09-12"}
