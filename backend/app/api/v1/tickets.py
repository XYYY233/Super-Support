from fastapi import APIRouter, File, UploadFile

from app.api.v1.reviews import classify_review, get_categories, import_reviews
from app.schemas.review import ReviewInput, ReviewProcessed, ReviewBatchResult

router = APIRouter()


@router.get("/", response_model=list[ReviewProcessed])
def list_tickets() -> list[ReviewProcessed]:
    return []


@router.post("/", response_model=ReviewProcessed)
def create_ticket(payload: ReviewInput) -> ReviewProcessed:
    return classify_review(payload)


@router.post("/import", response_model=ReviewBatchResult)
async def import_ticket_reviews(file: UploadFile = File(...)):
    return await import_reviews(file)


@router.get("/categories")
def ticket_categories():
    return get_categories()
