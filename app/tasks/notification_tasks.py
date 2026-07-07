import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.notification_tasks.send_delivery_assigned")
def send_delivery_assigned(delivery_id: int, driver_name: str, customer_email: str = None):
    """Notify customer that driver has been assigned."""
    logger.info(f"[NOTIFY] Delivery {delivery_id} assigned to driver {driver_name}")
    # In production: integrate SMTP / push notification here
    if customer_email:
        logger.info(f"[EMAIL] Sending assignment email to {customer_email}")
    return {"status": "sent", "type": "delivery_assigned", "delivery_id": delivery_id}


@celery_app.task(name="app.tasks.notification_tasks.send_driver_started")
def send_driver_started(delivery_id: int, customer_email: str = None):
    """Notify customer that driver started the trip."""
    logger.info(f"[NOTIFY] Driver started trip for delivery {delivery_id}")
    return {"status": "sent", "type": "driver_started", "delivery_id": delivery_id}


@celery_app.task(name="app.tasks.notification_tasks.send_delivery_completed")
def send_delivery_completed(delivery_id: int, customer_email: str = None):
    """Notify customer that delivery is completed."""
    logger.info(f"[NOTIFY] Delivery {delivery_id} completed")
    return {"status": "sent", "type": "delivery_completed", "delivery_id": delivery_id}


@celery_app.task(name="app.tasks.notification_tasks.send_delivery_cancelled")
def send_delivery_cancelled(delivery_id: int, customer_email: str = None):
    """Notify customer that delivery was cancelled."""
    logger.info(f"[NOTIFY] Delivery {delivery_id} cancelled")
    return {"status": "sent", "type": "delivery_cancelled", "delivery_id": delivery_id}


@celery_app.task(name="app.tasks.notification_tasks.send_delivery_delayed")
def send_delivery_delayed(delivery_id: int, customer_email: str = None):
    """Notify customer that delivery is delayed."""
    logger.info(f"[NOTIFY] Delivery {delivery_id} is delayed")
    return {"status": "sent", "type": "delivery_delayed", "delivery_id": delivery_id}
