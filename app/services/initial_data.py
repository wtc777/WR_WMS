from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.role import Role
from app.models.user import User


def init_db(db: Session) -> None:
    admin_role = db.query(Role).filter(Role.name == "Administrator").first()
    if not admin_role:
        admin_role = Role(name="Administrator", description="System administrator", is_system=True)
        db.add(admin_role)
        db.commit()
        db.refresh(admin_role)
    if not db.query(User).filter(User.username == "admin").first():
        user = User(
            username="admin",
            full_name="Administrator",
            email="admin@example.com",
            role_id=admin_role.id,
            hashed_password=get_password_hash("admin123"),
            is_active=True,
        )
        db.add(user)
        db.commit()
