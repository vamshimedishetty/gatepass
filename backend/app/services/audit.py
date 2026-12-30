from app.models.operations import AuditLog
def log(db,user,action,entity,details=""):
    db.add(AuditLog(actor_user_id=getattr(user,"id",None),
        actor_name=getattr(user,"display_name","system"),
        actor_role=getattr(user,"role","system"),
        action=action,entity=str(entity),details=str(details)[:2000]))
