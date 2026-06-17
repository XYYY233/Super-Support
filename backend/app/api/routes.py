from fastapi import APIRouter

from app.api.v1 import health, reviews, tickets

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(reviews.router, prefix="/v1/reviews", tags=["reviews"])
router.include_router(tickets.router, prefix="/v1/tickets", tags=["tickets"])

