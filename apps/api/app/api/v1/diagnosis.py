from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.ratelimit import limited
from app.db.session import get_db
from app.diagnosis.consent import adaptive_on
from app.diagnosis.select import next_probe
from app.diagnosis.summary import skill_summary, worth_checking
from app.knowledge import get_knowledge
from app.models import User
from app.schemas.diagnosis import KnowledgeOut, NextQuestionOut, SkillOut, WorthCheckingOut

router = APIRouter(tags=["diagnosis"])

_diagnosis_user = limited("diagnosis", lambda s: s.rate_limit_diagnosis_per_minute, 60)

NOTE = (
    "Based only on the lines you have written here. It is not a grade or a measure of ability, "
    "and it can be wrong."
)
OFF_NOTE = "Adaptive practice is off, so Grasp is not estimating your skills. Your work is still checked and marked."


@router.post("/diagnosis/next", response_model=NextQuestionOut)
def next_question(db: Session = Depends(get_db), user: User = Depends(_diagnosis_user)) -> NextQuestionOut:
    if not adaptive_on(db, user.id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Turn on adaptive practice in Settings to get recommendations.")
    knowledge = get_knowledge()
    decision, probe = next_probe(db, user.id, knowledge)
    flagged = set(worth_checking(db, user.id, knowledge))
    reason = (
        "Follows up on something in your earlier working."
        if flagged & {h.misconception for h in probe.hypotheses}
        else "Helps build a picture of what you can do."
    )
    return NextQuestionOut(family_id=decision.family_id, seed=decision.seed, title=probe.title, reason_label=reason)


@router.get("/students/me/knowledge", response_model=KnowledgeOut)
def my_knowledge(db: Session = Depends(get_db), user: User = Depends(_diagnosis_user)) -> KnowledgeOut:
    if not user.adaptive_enabled:
        return KnowledgeOut(enabled=False, skills=[], worth_checking=[], note=OFF_NOTE)
    knowledge = get_knowledge()
    return KnowledgeOut(
        enabled=True,
        skills=[
            SkillOut(id=i, title=t, status=s, evidence_count=n)  # type: ignore[arg-type]
            for i, t, s, n in skill_summary(db, user.id, knowledge)
        ],
        worth_checking=[
            WorthCheckingOut(id=m, title=knowledge.misconceptions[m].title)
            for m in worth_checking(db, user.id, knowledge)
        ],
        note=NOTE,
    )
