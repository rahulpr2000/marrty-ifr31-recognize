"""
Face Recognition — Lambda handler.

Triggered by AWS IoT Core topic rule when a device
publishes a face image to 'marrty/{device_id}/recognize'.
"""

from utils.logger import get_logger
import service

logger = get_logger(__name__)


def lambda_handler(event: dict, context) -> dict:
    """
    IoT-triggered Lambda handler for face recognition.

    The IoT Rule SQL extracts device_id from the topic:
        SELECT *, topic(2) AS device_id FROM 'marrty/+/recognize'

    Expected event payload from device:
        {
            "device_id": "device-001",
            "image": "<base64-encoded-jpeg>"
        }
    """
    try:
        device_id = event.get("device_id", "unknown")
        image_base64 = event.get("image", "")

        logger.info("Recognition request received", extra={"device_id": device_id})

        if not image_base64:
            logger.error("No image in payload", extra={"device_id": device_id})
            return {"match": False, "message": "No image provided"}

        # Delegate to service
        result = service.recognize_and_log(device_id, image_base64)
        return result

    except Exception:
        logger.error("Unhandled exception in recognition handler", exc_info=True)
        return {"match": False, "message": "Internal error"}
