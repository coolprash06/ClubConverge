from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List
from app.database import get_db
from app.models.verdict import Verdict
from app.models.user import User
from app.auth import require_active_user
from app.schemas.verdict import RankedVerdictResponse
from app.services.verdict_ranking import rank_verdicts

router = APIRouter(prefix="/api/verdicts", tags=["verdicts"])

@router.get("", response_model=List[RankedVerdictResponse])
def get_ranked_verdicts(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_active_user)
):
    verdicts = db.query(Verdict).options(
        joinedload(Verdict.event),
        joinedload(Verdict.analyzer)
    ).all()
    
    try:
        ranked = rank_verdicts(verdicts)
        return ranked
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
