# Create and activate the virtual environment (Run these commands in your terminal)
# python -m venv kiwanja_venv
# source kiwanja_venv/bin/activate  # On Windows, use `kiwanja_venv\Scripts\activate`
# pip install fastapi uvicorn

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.project import projects
from app.routers import tasks, geofences, users, auth, attendance

app = FastAPI(
    title="Kiwanja API",
    description="A FastAPI application for Kiwanja.",
    version="1.0.0",
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(attendance.router)
app.include_router(users.router)
app.include_router(
    projects.router, prefix="/api/v1/projects", tags=["projects"])
app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["tasks"])
app.include_router(
    geofences.router, prefix="/api/v1/geofences", tags=["geofences"])


@app.get("/")
def read_root():
    return {
        "message": "Welcome to Kiwanja API",
        "docs_url": "/docs",
        "redoc_url": "/redoc"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
