"""
Face recognition service — core business logic.

Triggered by IoT Core when a device publishes a face image.
Searches Rekognition for a match, logs attendance, and
publishes the result back to the device via MQTT.
"""

import os
import json
import base64
from datetime import datetime, timezone

from utils.aws_clients import (
    get_rekognition_client,
    get_dynamodb_resource,
    get_iot_client,
)
from utils.logger import get_logger

logger = get_logger(__name__)

# Configuration
COLLECTION_ID = os.environ.get("REKOGNITION_COLLECTION_ID", "")
STUDENTS_TABLE = os.environ.get("STUDENTS_TABLE", "")
FACULTY_TABLE = os.environ.get("FACULTY_TABLE", "")
ATTENDANCE_TABLE = os.environ.get("ATTENDANCE_TABLE", "")

# Minimum confidence for a face match (percentage)
MATCH_CONFIDENCE_THRESHOLD = 90.0


def recognize_and_log(device_id: str, image_base64: str) -> dict:
    """
    Recognize a face and log attendance.

    Steps:
        1. Decode the base64 image
        2. Search Rekognition for matching face
        3. If match found: lookup person, log attendance, publish success
        4. If no match: publish failure back to device

    Args:
        device_id: IoT device identifier
        image_base64: Base64-encoded JPEG image from device

    Returns:
        Recognition result dictionary
    """
    # Decode the image
    try:
        image_bytes = base64.b64decode(image_base64)
    except Exception:
        logger.error("Failed to decode base64 image", extra={"device_id": device_id})
        result = _build_result(match=False, message="Invalid image data")
        _publish_result(device_id, result)
        return result

    # Search Rekognition
    match = _search_face(image_bytes)

    if not match:
        logger.info("No face match found", extra={"device_id": device_id})
        result = _build_result(match=False, message="Face not recognized")
        _publish_result(device_id, result)
        return result

    person_id = match["person_id"]
    confidence = match["confidence"]

    # Lookup the person's details
    person = _lookup_person(person_id)
    if not person:
        logger.warning(
            "Matched face but person not found in database",
            extra={"person_id": person_id, "device_id": device_id},
        )
        result = _build_result(match=False, message="Person record not found")
        _publish_result(device_id, result)
        return result

    # Log attendance
    attendance_record = _log_attendance(
        person_id=person_id,
        name=person["name"],
        person_type=person["type"],
        batch=person.get("batch", ""),
        device_id=device_id,
        confidence=confidence,
    )

    # Build and publish success result
    result = _build_result(
        match=True,
        message=f"Welcome {person['name']}",
        name=person["name"],
        person_id=person_id,
        person_type=person["type"],
        confidence=confidence,
        timestamp=attendance_record["timestamp"],
    )

    _publish_result(device_id, result)

    logger.info(
        "Attendance marked",
        extra={
            "person_id": person_id,
            "name": person["name"],
            "confidence": confidence,
            "device_id": device_id,
        },
    )

    return result


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _search_face(image_bytes: bytes) -> dict | None:
    """
    Search for a matching face in the Rekognition collection.

    Returns:
        Dict with person_id and confidence, or None if no match
    """
    client = get_rekognition_client()

    try:
        response = client.search_faces_by_image(
            CollectionId=COLLECTION_ID,
            Image={"Bytes": image_bytes},
            FaceMatchThreshold=MATCH_CONFIDENCE_THRESHOLD,
            MaxFaces=1,
        )
    except client.exceptions.InvalidParameterException:
        logger.warning("No face detected in image")
        return None
    except Exception:
        logger.error("Rekognition search failed", exc_info=True)
        return None

    face_matches = response.get("FaceMatches", [])
    if not face_matches:
        return None

    best_match = face_matches[0]
    return {
        "person_id": best_match["Face"]["ExternalImageId"],
        "confidence": round(best_match["Similarity"], 2),
        "face_id": best_match["Face"]["FaceId"],
    }


def _lookup_person(person_id: str) -> dict | None:
    """
    Lookup person details from the appropriate DynamoDB table.

    Returns:
        Dict with name, type, and batch (for students)
    """
    dynamodb = get_dynamodb_resource()

    if person_id.startswith("STU-"):
        table = dynamodb.Table(STUDENTS_TABLE)
        response = table.get_item(Key={"student_id": person_id})
        item = response.get("Item")
        if item:
            return {
                "name": item["name"],
                "type": "student",
                "batch": item.get("batch", ""),
            }

    elif person_id.startswith("FAC-"):
        table = dynamodb.Table(FACULTY_TABLE)
        response = table.get_item(Key={"faculty_id": person_id})
        item = response.get("Item")
        if item:
            return {
                "name": item["name"],
                "type": "faculty",
                "role": item.get("role", ""),
            }

    return None


def _log_attendance(
    person_id: str,
    name: str,
    person_type: str,
    batch: str,
    device_id: str,
    confidence: float,
) -> dict:
    """Log an attendance record in DynamoDB."""
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(ATTENDANCE_TABLE)

    now = datetime.now(timezone.utc)
    timestamp = now.isoformat()
    date_only = now.strftime("%Y-%m-%d")

    record = {
        "person_id": person_id,
        "timestamp": timestamp,
        "name": name,
        "person_type": person_type,
        "batch": batch,
        "device_id": device_id,
        "confidence": int(confidence),
        "date": date_only,
    }

    table.put_item(Item=record)
    return record


def _publish_result(device_id: str, result: dict) -> None:
    """Publish recognition result to the device via MQTT."""
    try:
        iot = get_iot_client()
        topic = f"marrty/{device_id}/result"
        iot.publish(
            topic=topic,
            qos=1,
            payload=json.dumps(result),
        )
    except Exception:
        logger.error(
            "Failed to publish MQTT result",
            extra={"device_id": device_id},
            exc_info=True,
        )


def _build_result(match: bool, message: str, **kwargs) -> dict:
    """Build a standardized recognition result."""
    result = {
        "match": match,
        "message": message,
    }
    result.update(kwargs)
    return result
