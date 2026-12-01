from fastapi import APIRouter
from app.api.v1.routes import (
    health,
    system,
    auth,
    users,
    transactions,
    rules,
    alerts,
    entities,
    cases,
    graph,
    ml,
)

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health & Probes"])
api_router.include_router(system.router, tags=["System Diagnostics"])
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(transactions.router)
api_router.include_router(rules.router)
api_router.include_router(alerts.router)
api_router.include_router(entities.router)
api_router.include_router(cases.router)
api_router.include_router(graph.router)
api_router.include_router(ml.router)
