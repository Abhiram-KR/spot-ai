from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.destination_models import DestinationRequest
from app.services.destination_service import DestinationService


router = APIRouter(tags=["SPOT AI Destination"])
destination_service = DestinationService()


@router.post("/spot/destination")
def get_destination_intelligence(request: DestinationRequest):
    try:
        return {
            "success": True,
            "data": destination_service.build(
                destination=request.destination,
                origin=request.origin,
                start_date=request.startDate,
                end_date=request.endDate,
                travellers=request.travellers,
                budget=request.budget,
                categories=request.categories,
            ),
        }
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Destination intelligence failed: {exc}",
        ) from exc
