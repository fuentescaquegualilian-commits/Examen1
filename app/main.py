from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.session import Base, engine
from app.models import *  # noqa
from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.vehicles import router as vehicles_router
from app.routers.workshops import router as workshops_router
from app.routers.incidents import router as incidents_router
from app.routers.payments import router as payments_router
from app.routers.notifications import router as notifications_router
from app.routers.metrics import router as metrics_router

Base.metadata.create_all(bind=engine)
Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

app = FastAPI(title=settings.APP_NAME)
app.mount('/storage', StaticFiles(directory=settings.UPLOAD_DIR), name='storage')

origins = [
    "http://localhost:4200",
    "http://127.0.0.1:4200",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get('/')
def root():
    return {
        'app': settings.APP_NAME,
        'environment': settings.APP_ENV,
        'status': 'ok',
        'docs': '/docs',
    }


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(vehicles_router)
app.include_router(workshops_router)
app.include_router(incidents_router)
app.include_router(payments_router)
app.include_router(notifications_router)
app.include_router(metrics_router)
