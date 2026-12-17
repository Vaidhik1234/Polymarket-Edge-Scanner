"""Evaluate explicitly mapped observations from operator-selected resolution APIs."""
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

import httpx
from pydantic import AwareDatetime, BaseModel, HttpUrl, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.evidence import Submission, save
from app.models import Condition, Evaluation, EvaluationEvidence
from app.rules import Expression, Finding, OPS, Review, latest, store_review


class Mapping(BaseModel):
    market_id:str
    rule_version:int
    criterion:str
    url:HttpUrl
    value_pointer:str
    time_pointer:str
    unit:str
    interpretation:Literal["event_occurs_when_threshold_met"]


def pointer(document,path):
    if not path.startswith("/"):
        raise ValueError("Use a JSON pointer beginning with /")
    for part in path[1:].split("/"):
        part=part.replace("~1","/").replace("~0","~")
        document=document[int(part)] if isinstance(document,list) else document[part]
    return document


def observe(db, config, document):
    rule=latest(db,config.market_id,lock=True)
    if rule.version!=config.rule_version or not rule.expression:
        return
    expr=Expression.model_validate(rule.expression)
    criterion=next((c for c in expr.criteria if c.key==config.criterion),None)
    if not criterion or not criterion.threshold or criterion.exclusions or expr.review_notes:
        return
    threshold=criterion.threshold
    if threshold.unit!=config.unit:
        raise ValueError("Resolution feed unit differs from the condition")
    stamp=TypeAdapter(AwareDatetime).validate_python(pointer(document,config.time_pointer))
    if stamp>datetime.now(timezone.utc) or (expr.deadline and stamp>expr.deadline) or (expr.starts_at and stamp<expr.starts_at):
        return
    value=Decimal(str(pointer(document,config.value_pointer)))
    if not value.is_finite() or not OPS[threshold.comparison](value,threshold.value):
        return
    entry=Submission(url=config.url,title=criterion.description[:500],published_at=stamp,
                     excerpt=f"{config.value_pointer} = {value} {config.unit} at {stamp.isoformat()}",
                     markets={config.market_id:"supporting"})
    identifier=save(db,entry,"resolution API",str(config.url))
    findings=[Finding(key=criterion.key,status="Met",value=value,unit=config.unit,event_at=stamp)]
    citations={criterion.key:[str(identifier)]}
    conditions=db.scalars(select(Condition).where(Condition.rule_version_id==rule.id)).all()
    for condition in conditions:
        if condition.condition_key==criterion.key:
            continue
        previous=db.scalar(select(Evaluation).where(Evaluation.condition_id==condition.id)
                           .order_by(Evaluation.evaluated_at.desc()).limit(1))
        if previous and previous.rationale.startswith(("Operator-reviewed finding: ","Recorded finding: ")):
            finding=Finding.model_validate_json(previous.rationale.split(": ",1)[1])
            refs=db.scalars(select(EvaluationEvidence.evidence_id).where(EvaluationEvidence.evaluation_id==previous.id)).all()
            findings.append(finding)
            citations[finding.key]=[str(ref) for ref in refs]
    store_review(config.market_id,Review(version=rule.version,expression=expr,findings=findings,citations=citations),db)
    db.commit()


def poll():
    for raw in json.loads(os.getenv("THRESHOLD_FEEDS_JSON") or "[]"):
        config=Mapping.model_validate(raw)
        with httpx.stream("GET",str(config.url),timeout=12) as response:
            response.raise_for_status()
            body=bytearray()
            for chunk in response.iter_bytes(chunk_size=65536):
                body.extend(chunk)
                if len(body)>2_000_000:
                    raise ValueError("Resolution API response exceeds limit")
        with Session(engine()) as db:
            observe(db,config,json.loads(body,parse_float=Decimal))
