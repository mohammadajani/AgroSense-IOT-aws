import json
from datetime import datetime, timezone
from decimal import Decimal

import boto3

table = boto3.resource("dynamodb").Table("AgroSenseReadings")
cloudwatch = boto3.client("cloudwatch")


def lambda_handler(event, context):
    sent = datetime.fromisoformat(event["sentAt"].replace("Z", "+00:00"))
    if sent.tzinfo is None:
        raise ValueError("sentAt must include a timezone")
    sent_at = sent.astimezone(timezone.utc).isoformat(timespec="milliseconds")
    received_ms = int(event["receivedAtMs"])
    latency_ms = received_ms - round(sent.timestamp() * 1000)
    farm, device = event["farmId"], event["deviceId"]

    values = {
        name: Decimal(str(event[name]))
        for name in ("temperatureC", "soilMoisturePct", "humidityPct")
    }
    if not all(value.is_finite() for value in values.values()):
        raise ValueError("Readings must be finite numbers")
    for name in ("soilMoisturePct", "humidityPct"):
        if not 0 <= values[name] <= 100:
            raise ValueError(f"{name} must be between 0 and 100")

    # A duplicate MQTT delivery uses the original item's primary key.
    table.put_item(Item={
        "deviceKey": f"{farm}#{device}",
        "sentAt": sent_at,
        "receivedAtMs": received_ms,
        "latencyMs": latency_ms,
        **values,
    })

    dimensions = [
        {"Name": "Farm", "Value": farm},
        {"Name": "Device", "Value": device},
    ]
    metrics = {**values, "ReadingsReceived": 1}
    if latency_ms >= 0:
        metrics["IngestionLatencyMs"] = latency_ms

    cloudwatch.put_metric_data(
        Namespace="AgroSense",
        MetricData=[
            {"MetricName": name, "Dimensions": dimensions, "Value": float(value)}
            for name, value in metrics.items()
        ],
    )
    print(json.dumps({
        "event": "telemetry_received",
        "farmId": farm,
        "deviceId": device,
        "sentAt": sent_at,
        "receivedAtMs": received_ms,
        "latencyMs": latency_ms,
    }))
