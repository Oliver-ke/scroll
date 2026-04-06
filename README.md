# Scroll

A human-in-the-loop content writer assistant. Every piece of content starts with interactive questions that draw out the writer's real experience, opinions, and unique angle — not generic AI output. The system researches, writes, and polishes based on what *you* actually know, so the result reads as something you wrote, not something a machine guessed at.

Supports blog posts, LinkedIn posts, and Twitter/X threads with automated research, image generation, and plagiarism checking.

![App UI](docs/app_ui.png)

![Architecture](docs/architecture.png)

## How It Works

A Chainlit chat interface orchestrates three AI agents via the Claude Agent SDK:

1. **Orchestrator** (Claude Sonnet) — gathers context through pre-writing questions, then coordinates the pipeline
2. **Researcher** (Claude Haiku) — runs targeted web searches via Tavily, saves findings to `content/research/`
3. **Writer** (Claude Sonnet) — produces the final content following practitioner-first writing guidelines

After writing, the orchestrator generates a cover image (Google Gemini) and runs a plagiarism check (Tavily).

![Workflow](docs/workflow.png)

## Project Structure

```
src/
  main.py              # Chainlit entry point (slim, imports only)
  config.py            # Shared paths and env loading
  agents.py            # Agent definitions + SDK client config
  handlers.py          # Chainlit event handlers (message, resume, etc.)
  starters.py          # Conversation starter options
  auth.py              # Password auth callback
  db.py                # SQLite setup + Chainlit data layer
  storage.py           # S3 content sync
  prompts/             # All agent prompts
  tools/               # MCP tools (web_search, generate_image, check_plagiarism)
infra/                 # Terraform (ECS Fargate, CloudFront, Lambda, S3)
content/               # Generated output (research, articles, images)
```

## Quick Start

**Prerequisites:** Python 3.12+, [uv](https://docs.astral.sh/uv/)

```bash
# Install dependencies
uv sync

# Configure environment
cp .env.example .env
# Fill in: ANTHROPIC_API_KEY, GOOGLE_API_KEY, TAVILY_API_KEY, CHAINLIT_AUTH_SECRET

# Run
uv run chainlit run app.py
```

Open `http://localhost:8000` and log in with any username and the `CHAT_PASSWORD` (default: `admin`).

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Claude API access |
| `GOOGLE_API_KEY` | Yes | Gemini image generation |
| `TAVILY_API_KEY` | Yes | Web search + plagiarism check |
| `CHAINLIT_AUTH_SECRET` | Yes | JWT session signing |
| `CHAT_PASSWORD` | No | Login password (default: `admin`) |

Generate `CHAINLIT_AUTH_SECRET` with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## AWS Deployment

The app deploys to ECS Fargate with scale-to-zero (shuts down after 20 min of inactivity, wakes on request). SQLite is replicated to S3 via Litestream.

```bash
cd infra
terraform init
terraform apply

# Build and push Docker image
ECR_URL=$(terraform output -raw ecr_repository_url)
aws ecr get-login-password --region eu-west-1 | docker login --username AWS --password-stdin $ECR_URL
docker build --platform linux/amd64 -t $ECR_URL:latest ..
docker push $ECR_URL:latest

# First deploy: force ECS to pull the image
aws ecs update-service --cluster scroll --service scroll --force-new-deployment --region eu-west-1
```

Infrastructure: CloudFront → Lambda Function URL (router) → ECS Fargate. Estimated cost: ~$6/month at low traffic.

TLS is handled by Caddy (reverse proxy) inside the container with a self-signed certificate. On first visit after a redirect to the Fargate IP, the browser will show a "Your connection is not private" warning — click **Advanced → Proceed** to continue. The connection is fully encrypted.

## Tech Stack

- **UI**: [Chainlit](https://chainlit.io)
- **Agents**: [Claude Agent SDK](https://docs.anthropic.com/en/docs/agents/claude-agent-sdk)
- **Models**: Claude Sonnet (orchestrator + writer), Claude Haiku (researcher)
- **Tools**: Tavily (search), Google Gemini (images)
- **TLS**: Caddy (self-signed cert, auto-generated at container start)
- **Infra**: ECS Fargate, CloudFront, Lambda, S3, Litestream, Terraform
