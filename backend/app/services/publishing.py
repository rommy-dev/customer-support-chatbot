"""Publication d'un événement depuis un service qui tient une session SQLAlchemy."""

from sqlalchemy.orm import Session

from app.events import Event, event_bus


async def publish_event(db: Session, event: Event) -> None:
    """Publie l'événement puis fait relire les objets de la session.

    Les abonnés (machine à états, affectation…) écrivent avec leur propre session :
    sans `expire_all`, le service renverrait un état périmé (ex. une conversation
    encore EN_COURS_AGENT alors que l'abonné l'a passée à RESOLUE).
    Le service doit avoir **commité** avant de publier.
    """
    await event_bus.publish(event)
    db.expire_all()
