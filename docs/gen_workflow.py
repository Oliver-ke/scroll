"""Generate content generation workflow diagram with AWS icons.

Uses appropriate icons:
- ECS for AI agents (they run inside the Fargate container)
- SaaS/Generic for external API calls (Tavily, Gemini, Claude)
- S3 for file outputs
- User for start/end
"""

from diagrams import Diagram, Edge, Cluster
from diagrams.aws.compute import ECS, Fargate
from diagrams.aws.storage import S3
from diagrams.onprem.client import User
from diagrams.saas.chat import Slack
from diagrams.generic.network import Firewall
from diagrams.programming.language import Python

graph_attr = {
    "fontsize": "14",
    "bgcolor": "white",
    "pad": "0.5",
    "nodesep": "0.6",
    "ranksep": "0.8",
}

with Diagram(
    "Scroll - Content Generation Workflow",
    filename="docs/workflow",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    outformat="png",
):
    user = User("User Input")

    with Cluster("1. Context Gathering"):
        orchestrator = ECS("Orchestrator\n(Claude Sonnet)")
        questions = Python("Pre-writing\nQuestions (1-6)")

    with Cluster("2. Research Phase"):
        researcher = ECS("Researcher Agent\n(Claude Haiku)")
        tavily_search = Firewall("Tavily API\nWeb Search")
        research_output = S3("content/research/\n<slug>.md")

    with Cluster("3. Writing Phase"):
        writer = ECS("Writer Agent\n(Claude Sonnet)")
        claude_api = Firewall("Anthropic API\n(Sonnet)")
        blog_output = S3("content/blogs/\n<slug>/index.md")

    with Cluster("4. Image Generation"):
        gemini = Firewall("Google Gemini\nImage API")
        image_output = S3("content/blogs/\n<slug>/hero.png")

    with Cluster("5. Quality Check"):
        plagiarism = Firewall("Tavily API\nPlagiarism Check")

    with Cluster("6. Persistence"):
        s3_sync = S3("S3 Bucket\nSync All Content")

    completion = User("Report to User\nFile paths + summary")

    # Flow
    user >> Edge(label="message") >> orchestrator
    orchestrator >> Edge(label="ask") >> questions
    questions >> Edge(label="answers", style="dashed") >> orchestrator

    orchestrator >> Edge(label="dispatch", color="blue") >> researcher
    researcher >> Edge(label="HTTP", color="orange") >> tavily_search
    tavily_search >> Edge(label="results") >> researcher
    researcher >> Edge(label="save", color="green") >> research_output

    orchestrator >> Edge(label="dispatch +\nresearch context", color="blue") >> writer
    writer >> Edge(label="HTTP", color="darkred") >> claude_api
    claude_api >> Edge(label="article") >> writer
    writer >> Edge(label="save", color="green") >> blog_output

    orchestrator >> Edge(label="HTTP", color="purple") >> gemini
    gemini >> Edge(label="save", color="green") >> image_output

    orchestrator >> Edge(label="HTTP", color="orange") >> plagiarism
    plagiarism >> Edge(label="LOW risk", color="green") >> s3_sync
    plagiarism >> Edge(label="HIGH risk\nrevise", color="red", style="dashed") >> writer

    s3_sync >> Edge(label="done") >> completion
