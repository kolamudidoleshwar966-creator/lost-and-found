from typing import Optional
from sqlalchemy.orm import Session

from app.models.models import Notification, User


class NotificationAgent:
    """
    Notification Agent:
    - Creates persistent in-app notifications with timestamps and read/unread status.
    - Supports notifying individual users as well as all active campus administrators.
    """

    def notify_user(
        self,
        db: Session,
        user_id: int,
        title: str,
        message: str,
        notification_type: str = "match_found",
        related_match_id: Optional[int] = None,
        related_item_type: Optional[str] = None,
        related_item_id: Optional[int] = None,
    ) -> Notification:
        notif = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            related_match_id=related_match_id,
            related_item_type=related_item_type,
            related_item_id=related_item_id,
            is_read=False,
        )
        db.add(notif)
        db.flush()
        return notif

    def notify_admins(
        self,
        db: Session,
        title: str,
        message: str,
        notification_type: str = "admin_alert",
        related_match_id: Optional[int] = None,
    ) -> None:
        admins = db.query(User).filter(User.role == "admin", User.is_active == True).all()  # noqa: E712
        for admin in admins:
            self.notify_user(
                db=db,
                user_id=admin.id,
                title=title,
                message=message,
                notification_type=notification_type,
                related_match_id=related_match_id,
            )


notification_agent = NotificationAgent()
