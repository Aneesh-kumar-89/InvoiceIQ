from ..models.db import AuditLog


def audit(ctx, action, entity, entity_id=None, changes=None):
    ctx.db.add(AuditLog(organization_id=ctx.org_id, user_id=ctx.user.id, action=action, entity=entity,
                        entity_id=entity_id, changes=changes))
