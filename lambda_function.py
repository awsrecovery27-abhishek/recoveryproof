import json
import boto3
import hashlib
import os
import uuid
from datetime import datetime, timezone

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

BUCKET_NAME = os.environ["BACKUP_BUCKET"]
TABLE_NAME = os.environ["RECOVERY_TABLE"]

table = dynamodb.Table(TABLE_NAME)

def calculate_sha256(data):
    return hashlib.sha256(data).hexdigest()

def lambda_handler(event, context):
    try:
        body = json.loads(event.get("body", "{}"))
        action = body.get("action")
        file_key = body.get("file_key")

        if not file_key:
            return response(400, {"error": "Missing file_key"})

        if action == "register":
            original = s3.get_object(Bucket=BUCKET_NAME, Key=file_key)
            original_data = original["Body"].read()
            original_hash = calculate_sha256(original_data)
            recovery_id = str(uuid.uuid4())

            table.put_item(Item={
                "recovery_id": recovery_id,
                "file_key": file_key,
                "original_hash": original_hash,
                "created_at": datetime.now(timezone.utc).isoformat()
            })

            return response(200, {
                "status": "REGISTERED",
                "recovery_id": recovery_id,
                "sha256": original_hash
            })

        elif action == "verify":
            recovery_id = body.get("recovery_id")
            if not recovery_id:
                return response(400, {"error": "Missing recovery_id"})

            record = table.get_item(
                Key={"recovery_id": recovery_id},
                ConsistentRead=True
            ).get("Item")

            if not record:
                return response(404, {"error": "Recovery record not found"})

            original = s3.get_object(Bucket=BUCKET_NAME, Key=record["file_key"])
            recovered = s3.get_object(Bucket=BUCKET_NAME, Key=file_key)

            original_hash = calculate_sha256(original["Body"].read())
            recovered_hash = calculate_sha256(recovered["Body"].read())

            passed = (
                original_hash == record["original_hash"]
                and recovered_hash == record["original_hash"]
            )

            report = {
                "recovery_id": recovery_id,
                "original_hash": original_hash,
                "recovered_hash": recovered_hash,
                "status": "PASS" if passed else "FAIL",
                "verified_at": datetime.now(timezone.utc).isoformat()
            }

            table.update_item(
                Key={"recovery_id": recovery_id},
                UpdateExpression="SET last_status = :s, last_verified = :t",
                ExpressionAttributeValues={
                    ":s": report["status"],
                    ":t": report["verified_at"]
                }
            )

            return response(200, report)

        else:
            return response(400, {"error": "Invalid action"})

    except Exception as error:
        print("RecoveryProof error:", str(error))
        return response(500, {"error": "Internal verification error"})

def response(status_code, data):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(data)
    }
