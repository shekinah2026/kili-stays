from .models import AuditLog


def log_audit(*, actor, action, entity_type, entity_id, old_state="", new_state="", outcome="SUCCESS", metadata=None):
    return AuditLog.objects.create(
        actor=actor if actor and actor.is_authenticated else None,
        actor_role=getattr(actor, "role", "SYSTEM") if actor and actor.is_authenticated else "SYSTEM",
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        old_state=old_state,
        new_state=new_state,
        outcome=outcome,
        metadata=metadata or {},
    )