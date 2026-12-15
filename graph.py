from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.auth import require_role, hash_identifier
from app.ai import graph_engine

router = APIRouter(prefix="/api/graph", tags=["fraud-graph"])


@router.get("", response_model=schemas.GraphResponse)
def get_full_graph(db: Session = Depends(get_db), current_user: models.User = Depends(require_role("police", "admin"))):
    """Role-based access restricted to verified law-enforcement accounts (Section 17)."""
    payload = graph_engine.get_graph_payload(db)
    return payload


@router.post("/link")
def add_fraud_link(payload: schemas.FraudLinkIn, db: Session = Depends(get_db),
                    current_user: models.User = Depends(require_role("police", "admin"))):
    def get_or_create_entity(entity_type: str, raw_value: str) -> models.FraudEntity:
        value_hash = hash_identifier(raw_value)
        entity = db.query(models.FraudEntity).filter(models.FraudEntity.value_hash == value_hash).first()
        if not entity:
            entity = models.FraudEntity(entity_type=entity_type, value_hash=value_hash, report_count=1)
            db.add(entity)
            db.flush()
        else:
            entity.report_count += 1
        return entity

    entity_a = get_or_create_entity(payload.entity_a_type, payload.entity_a_value)
    entity_b = get_or_create_entity(payload.entity_b_type, payload.entity_b_value)

    link = models.FraudLink(
        entity_id_a=entity_a.entity_id,
        entity_id_b=entity_b.entity_id,
        relationship_type=payload.relationship_type,
        incident_id=payload.incident_id,
    )
    db.add(link)
    db.commit()
    return {"message": "Link added", "entity_a": entity_a.entity_id, "entity_b": entity_b.entity_id}


@router.get("/entity/{entity_id}/neighbors")
def get_entity_neighbors(entity_id: str, db: Session = Depends(get_db),
                          current_user: models.User = Depends(require_role("police", "admin"))):
    return graph_engine.get_entity_neighbors(db, entity_id)
