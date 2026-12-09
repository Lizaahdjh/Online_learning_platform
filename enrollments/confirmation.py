import logging
import time

logger = logging.getLogger(__name__)


def send_confirmation(attendee_email: str):
    """
    Імітація надсилання підтвердження (аналог LoggingRegistrationConfirmationSender).
    Чекає 2 секунди й логує.
    """
    logger.info("Sending confirmation to %s...", attendee_email)
    time.sleep(2)  # імітація зовнішнього I/O
    logger.info("Confirmation sent to %s.", attendee_email)
