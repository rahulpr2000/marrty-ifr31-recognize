# Marrty IFR31 - Recognize Face Service

Lambda function for real-time face recognition via IoT.

## Features
- **Trigger:** IoT Core rule on `marrty/+/recognize` topic.
- **Input:** Base64 encoded image payload.
- **Action:**
  1. Decodes image.
  2. Calls `rekognition.search_faces_by_image()`.
  3. Matches `FaceId` to Student.
  4. Records attendance in DynamoDB.
  5. Publishes result back to IoT topic `marrty/+/result`.

## Tech Stack
- Python 3.12
- Boto3 (Rekognition, DynamoDB, IoT Data Plane)
