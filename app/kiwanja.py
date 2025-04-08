from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.core.cache import RedisCache
from app.api.v1 import (
    auth, projects, tasks, staff, location,
    notification, import_export
)
from app.api.v1.websockets import task, location as location_ws

from starlette.middleware.trustedhost import TrustedHostMiddleware as ProxyHeadersMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import RedirectResponse



# Create FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs"
)

# """ class ForceHTTPSMiddleware(BaseHTTPMiddleware):
#     async def dispatch(self, request, call_next):
#         x_proto = request.headers.get("x-forwarded-proto")
#         if x_proto == "https":
#             # Let it go through
#             return await call_next(request)
#         # Force redirect to HTTPS version of URL
#         https_url = request.url.replace(scheme="https")
#         return RedirectResponse(url=str(https_url), status_code=307)

# app.add_middleware(ForceHTTPSMiddleware) """

# class HTTPSRedirectMiddleware(BaseHTTPMiddleware):
#     async def dispatch(self, request: Request, call_next):
#         if request.headers.get("X-Forwarded-Proto") == "http":
#             return RedirectResponse(url=f"https://{request.headers['host']}{request.url.path}")
#         response = await call_next(request)
#         return response

# app.add_middleware(HTTPSRedirectMiddleware)


# app.add_middleware(ProxyHeadersMiddleware)

# app.add_middleware(ProxyHeadersMiddleware, forwarded_allow_ips="*", trusted_hosts="*")

# Print the allowed origins
print("Allowed CORS Origins:", settings.BACKEND_CORS_ORIGINS)

@app.middleware("http")
async def log_request(request: Request, call_next):
    print(f"Incoming request: {request.url}")
    response = await call_next(request)
    return response

# @app.middleware("http")
# async def reject_http(request: Request, call_next):
#     if request.url.scheme != "https":
#         return JSONResponse(
#             status_code=307,
#             headers={"Location": str(request.url).replace("http://", "https://")},
#             content={"detail": "Redirecting to HTTPS"},
#         )
#     return await call_next(request)

@app.get("/headers")
async def read_root(request: Request):
    forwarded_proto = request.headers.get("X-Forwarded-Proto")
    return {"X-Forwarded-Proto": forwarded_proto}



@app.middleware("http")
async def debug_headers(request: Request, call_next):
    print("Headers received:", dict(request.headers))
    return await call_next(request)

# Set up CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    
)


# Include API routers
app.include_router(
    auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["authentication"])
app.include_router(
    projects.router, prefix=f"{settings.API_V1_STR}/projects", tags=["projects"])
app.include_router(
    tasks.router, prefix=f"{settings.API_V1_STR}/tasks", tags=["tasks"])
app.include_router(
    staff.router, prefix=f"{settings.API_V1_STR}/staff", tags=["staff"])
app.include_router(
    location.router, prefix=f"{settings.API_V1_STR}/location", tags=["location"])
app.include_router(notification.router,
                   prefix=f"{settings.API_V1_STR}/notifications", tags=["notifications"])
app.include_router(import_export.router,
                   prefix=f"{settings.API_V1_STR}/import-export", tags=["import-export"])

# Include WebSocket routers
app.include_router(task.router, tags=["websockets"])
app.include_router(location_ws.router, prefix=f"{settings.API_V1_STR}", tags=["websockets"])
# Include other WebSocket routers

# Global exception handler


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.detail},
        )
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"},
    )




# Startup event


# @app.on_event("startup")
# async def startup_event():
#     # Initialize connections, caches, etc.
#     pass

# # Shutdown event


# @app.on_event("shutdown")
# async def shutdown_event():
#     # Clean up resources
#     pass


@app.get("/")
async def root():
    return {
        "message": "Welcome to Kiwanja API",
        "version": settings.VERSION,
        "docs_url": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
