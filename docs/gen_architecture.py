"""Generate AWS architecture diagram with official AWS icons."""

from diagrams import Cluster, Diagram, Edge
from diagrams.aws.compute import ECS, Fargate, Lambda
from diagrams.aws.network import CloudFront, ElbApplicationLoadBalancer
from diagrams.aws.storage import S3
from diagrams.aws.database import Database
from diagrams.aws.management import Cloudwatch
from diagrams.aws.integration import SNS
from diagrams.aws.security import SecretsManager
from diagrams.aws.compute import ECR
from diagrams.onprem.client import User
from diagrams.onprem.network import Caddy

graph_attr = {
    "fontsize": "14",
    "bgcolor": "white",
    "pad": "0.5",
    "nodesep": "0.8",
    "ranksep": "1.0",
}

with Diagram(
    "Scroll - AWS Architecture",
    filename="docs/architecture",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    outformat="png",
):
    user = User("User")

    cf = CloudFront("CloudFront\nCDN + TLS")

    with Cluster("Routing Layer"):
        router = Lambda("Router Lambda\n(Function URL)")

    with Cluster("Scale-to-Zero"):
        cw_alarm = Cloudwatch("CloudWatch Alarm\n20 min inactivity")
        sns = SNS("SNS Topic")
        sleeper = Lambda("Sleeper Lambda\ndesired_count=0")

    with Cluster("ECS Fargate", graph_attr={"bgcolor": "#fff5f5"}):
        with Cluster("Container"):
            caddy = Caddy("Caddy\nTLS :443")
            chainlit = Fargate("Chainlit App\n(localhost:8000)")
            litestream = Database("Litestream\n+ SQLite")

        with Cluster("AI Agents"):
            orchestrator = ECS("Orchestrator\n(Sonnet)")
            researcher = ECS("Researcher\n(Haiku)")
            writer = ECS("Writer\n(Sonnet)")

    with Cluster("Storage"):
        s3_data = S3("S3 Data Bucket\ndb/ + content/")

    with Cluster("External APIs"):
        anthropic = Fargate("Anthropic\nClaude API")
        tavily = Fargate("Tavily\nSearch API")
        gemini = Fargate("Google\nGemini API")

    with Cluster("Security"):
        secrets = SecretsManager("Secrets Manager\nAPI Keys")
        ecr = ECR("ECR\nDocker Images")

    # User flow
    user >> Edge(label="HTTPS") >> cf
    cf >> Edge(label="origin") >> router
    router >> Edge(label="302 redirect\nto HTTPS IP", color="blue") >> caddy
    router >> Edge(label="wake", style="dashed", color="green") >> caddy
    caddy >> Edge(label="reverse proxy") >> chainlit

    # App internals
    chainlit >> orchestrator
    orchestrator >> Edge(label="dispatch") >> researcher
    orchestrator >> Edge(label="dispatch") >> writer

    # External APIs
    orchestrator >> Edge(color="darkred") >> anthropic
    researcher >> Edge(color="orange") >> tavily
    writer >> Edge(color="darkred") >> anthropic
    orchestrator >> Edge(color="purple") >> gemini

    # Storage
    litestream >> Edge(label="WAL sync", color="green") >> s3_data
    chainlit >> Edge(label="content sync", style="dashed", color="green") >> s3_data

    # Scale-to-zero
    cw_alarm >> Edge(label="alarm") >> sns
    sns >> Edge(label="invoke") >> sleeper
    sleeper >> Edge(label="scale down", style="dashed", color="red") >> chainlit

    # Security
    secrets >> Edge(style="dashed", color="gray") >> chainlit
    ecr >> Edge(style="dashed", color="gray") >> chainlit
