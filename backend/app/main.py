from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import backup
from .database import Base, SessionLocal, engine
from .routers import auth, leaderboard, members, poll, questions, settings, summary
from .seed import seed

@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
    backup.start_scheduler()
    yield


app = FastAPI(title="Challenge Board", lifespan=lifespan)

# Dev mode only: the Vite dev server on :5173 proxies /api here.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(questions.router)
app.include_router(poll.router)
app.include_router(summary.router)
app.include_router(leaderboard.router)
app.include_router(settings.router)
app.include_router(members.router)


# Production mode: serve the built React bundle from the same process.
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        # Real files (favicon etc.) are served as-is; every other route falls
        # back to index.html so React Router handles deep links and refreshes.
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        candidate = (FRONTEND_DIST / path).resolve()
        if path and candidate.is_file() and FRONTEND_DIST.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
