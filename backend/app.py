
from flask import Flask, jsonify
from datetime import datetime, timedelta, timezone
import boto3
import platform
import time
import os
import shutil

app = Flask(__name__)

AWS_REGION = "ap-south-1"
INSTANCE_ID = "i-0d6407e22c8daab86"

cloudwatch = boto3.client(
    "cloudwatch",
    region_name=AWS_REGION
)

@app.route("/")
def home():
    return jsonify({
        "project": "CloudOps360",
        "status": "Backend Online",
        "timestamp": datetime.now(timezone.utc).isoformat()
    })

@app.route("/api/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "CloudOps360 API"
    })

@app.route("/api/metrics")
def metrics():
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(hours=1)

    try:
        response = cloudwatch.get_metric_statistics(
            Namespace="AWS/EC2",
            MetricName="CPUUtilization",
            Dimensions=[
                {
                    "Name": "InstanceId",
                    "Value": INSTANCE_ID
                }
            ],
            StartTime=start_time,
            EndTime=end_time,
            Period=300,
            Statistics=["Average"]
        )

        datapoints = sorted(
            response.get("Datapoints", []),
            key=lambda item: item["Timestamp"]
        )

        return jsonify({
            "project": "CloudOps360",
            "instance_id": INSTANCE_ID,
            "region": AWS_REGION,
            "metric": "CPUUtilization",
            "unit": "Percent",
            "datapoints": [
                {
                    "timestamp": point["Timestamp"].isoformat(),
                    "average": round(point["Average"], 2)
                }
                for point in datapoints
            ],
            "latest_cpu": (
                round(datapoints[-1]["Average"], 2)
                if datapoints else None
            ),
            "source": "AWS CloudWatch"
        })

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500



@app.route("/api/system")
def system_info():
    uptime_seconds = float(open("/proc/uptime").read().split()[0])
    boot_timestamp = time.time() - uptime_seconds

    return jsonify({
        "hostname": platform.node(),
        "operating_system": platform.system(),
        "os_release": platform.release(),
        "python_version": platform.python_version(),
        "uptime_seconds": int(uptime_seconds),
        "boot_time_utc": datetime.fromtimestamp(
            boot_timestamp, timezone.utc
        ).isoformat(),
        "current_time_utc": datetime.now(timezone.utc).isoformat()
    })





@app.route("/api/disk")
def disk_info():
    disk = shutil.disk_usage("/")

    total = disk.total
    used = disk.used
    free = disk.free

    return jsonify({
        "filesystem": "/",
        "total_gb": round(total / (1024 ** 3), 2),
        "used_gb": round(used / (1024 ** 3), 2),
        "free_gb": round(free / (1024 ** 3), 2),
        "usage_percent": round((used / total) * 100, 2),
        "source": "Linux shutil.disk_usage"
    })


@app.route("/api/memory")
def memory_info():
    memory = {}

    with open("/proc/meminfo") as file:
        for line in file:
            key, value = line.split(":", 1)
            memory[key] = int(value.strip().split()[0])

    total = memory["MemTotal"]
    available = memory["MemAvailable"]
    used = total - available

    return jsonify({
        "total_mb": round(total / 1024, 2),
        "used_mb": round(used / 1024, 2),
        "available_mb": round(available / 1024, 2),
        "usage_percent": round((used / total) * 100, 2),
        "source": "Linux /proc/meminfo"
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000
    )
