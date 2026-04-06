"""Sleeper Lambda: scales ECS service to zero.

Triggered by CloudWatch alarm via SNS when no router
invocations are detected for the configured inactivity period.
"""

import os

import boto3

ecs = boto3.client("ecs")

CLUSTER = os.environ["ECS_CLUSTER"]
SERVICE = os.environ["ECS_SERVICE"]


def handler(event, context):
    response = ecs.describe_services(cluster=CLUSTER, services=[SERVICE])
    svc = response["services"][0]

    if svc["desiredCount"] > 0:
        ecs.update_service(cluster=CLUSTER, service=SERVICE, desiredCount=0)
        print(f"Scaled {SERVICE} to 0 (was {svc['desiredCount']})")
    else:
        print(f"Service {SERVICE} already at 0, no action needed")

    return {"status": "ok"}
