"""Router Lambda: redirects to running Fargate task or wakes ECS service.

Invoked via Lambda Function URL. Returns:
- 302 redirect to Fargate public IP if a task is running
- HTML "starting up" page if no tasks are running (and wakes the service)
"""

import os

import boto3

ecs = boto3.client("ecs")
ec2 = boto3.client("ec2")

CLUSTER = os.environ["ECS_CLUSTER"]
SERVICE = os.environ["ECS_SERVICE"]
APP_PORT = os.environ.get("APP_PORT", "8000")


def get_fargate_public_ip():
    """Get the public IP of the first running Fargate task."""
    tasks = ecs.list_tasks(cluster=CLUSTER, serviceName=SERVICE, desiredStatus="RUNNING")
    task_arns = tasks.get("taskArns", [])
    if not task_arns:
        return None

    task_details = ecs.describe_tasks(cluster=CLUSTER, tasks=[task_arns[0]])
    for task in task_details.get("tasks", []):
        for attachment in task.get("attachments", []):
            for detail in attachment.get("details", []):
                if detail["name"] == "networkInterfaceId":
                    eni_id = detail["value"]
                    eni = ec2.describe_network_interfaces(
                        NetworkInterfaceIds=[eni_id]
                    )
                    association = (
                        eni["NetworkInterfaces"][0]
                        .get("Association", {})
                    )
                    return association.get("PublicIp")
    return None


def get_service_status():
    """Return (desired_count, running_count) for the ECS service."""
    response = ecs.describe_services(cluster=CLUSTER, services=[SERVICE])
    svc = response["services"][0]
    return svc["desiredCount"], svc["runningCount"]


def wake_service():
    """Set desired_count to 1 to start a Fargate task."""
    ecs.update_service(cluster=CLUSTER, service=SERVICE, desiredCount=1)


STARTING_HTML = """<!DOCTYPE html>
<html>
<head>
  <meta http-equiv="refresh" content="30">
  <title>Starting up...</title>
  <style>
    body { font-family: system-ui; display: flex; justify-content: center;
           align-items: center; height: 100vh; margin: 0; background: #0f172a; color: #e2e8f0; }
    .container { text-align: center; }
    .spinner { width: 40px; height: 40px; border: 4px solid #334155;
               border-top-color: #818cf8; border-radius: 50%;
               animation: spin 1s linear infinite; margin: 0 auto 1rem; }
    @keyframes spin { to { transform: rotate(360deg); } }
  </style>
</head>
<body>
  <div class="container">
    <div class="spinner"></div>
    <h2>Starting up...</h2>
    <p>The app is booting. This page will refresh automatically.</p>
  </div>
</body>
</html>"""


def handler(event, context):
    desired, running = get_service_status()

    # Service is running — redirect to Fargate public IP
    if running > 0:
        ip = get_fargate_public_ip()
        if ip:
            path = event.get("rawPath", "/")
            query = event.get("rawQueryString", "")
            location = f"http://{ip}:{APP_PORT}{path}"
            if query:
                location += f"?{query}"

            return {
                "statusCode": 302,
                "headers": {"Location": location},
                "body": "",
            }

    # Service is stopped — wake it and show waiting page
    if desired == 0:
        wake_service()

    return {
        "statusCode": 503,
        "headers": {"Content-Type": "text/html", "Retry-After": "30"},
        "body": STARTING_HTML,
    }
