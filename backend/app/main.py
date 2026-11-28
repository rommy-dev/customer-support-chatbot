import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import admin, agents, auth, conversations, escalations, orders
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.log_redaction import install_token_redaction
from app.domain.state_machine import InvalidTransition
from app.events import event_bus
from app.events.handlers import register_handlers
from app.services.errors import ServiceError
from app.services.session_watcher import run_session_watcher
from app.ws import routes as ws_routes
from app.ws.manager import manager as ws_manager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Démarrage : abonnés du bus et surveillance des sessions (RM3). Arrêt : les retire."""
    watcher = None
    if app.state.register_event_handlers:
        register_handlers(event_bus, SessionLocal, ws_manager)
        watcher = asyncio.create_task(run_session_watcher(SessionLocal))
    yield
    if watcher is not None:
        watcher.cancel()
        with suppress(asyncio.CancelledError):
            await watcher
    event_bus.clear()
    ws_manager.clear()


# uvicorn configure ses journaux avant d'importer l'application : le filtre reste actif.
install_token_redaction()

app = FastAPI(title="Chatbot événementiel – API", version="0.2.0", lifespan=lifespan)
# Les tests unitaires de l'API le désactivent pour observer les événements seuls.
app.state.register_event_handlers = True

# Autorise le frontend Vite (autre origine) à appeler l'API avec le header Authorization.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ServiceError)
async def _service_error(_request: Request, error: ServiceError) -> JSONResponse:
    """Erreurs métier des services → même format que HTTPException : {"detail": "..."}."""
    return JSONResponse(
        status_code=error.status_code, content={"detail": error.message}
    )


@app.exception_handler(InvalidTransition)
async def _invalid_transition(
    _request: Request, error: InvalidTransition
) -> JSONResponse:
    """Action refusée par la machine à états (ex. écrire dans une conversation fermée)."""
    return JSONResponse(
        status_code=409,
        content={
            "detail": "Action impossible dans l'état actuel de la conversation",
            "state": error.state.value if error.state is not None else None,
            "event": error.event_type.value,
        },
    )


for router in (
    auth.router,
    admin.router,
    conversations.router,
    escalations.router,
    agents.router,
    orders.router,
):
    app.include_router(router, prefix="/api")


app.include_router(ws_routes.router)  # /ws, hors du préfixe /api


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}
