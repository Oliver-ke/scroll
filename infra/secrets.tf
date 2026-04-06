resource "aws_secretsmanager_secret" "app_secrets" {
  name = "${var.project_name}/app-secrets"
}

resource "aws_secretsmanager_secret_version" "app_secrets" {
  secret_id = aws_secretsmanager_secret.app_secrets.id

  secret_string = jsonencode({
    ANTHROPIC_API_KEY    = var.anthropic_api_key
    GOOGLE_API_KEY       = var.google_api_key
    TAVILY_API_KEY       = var.tavily_api_key
    CHAINLIT_AUTH_SECRET = var.chainlit_auth_secret
    CHAT_PASSWORD        = var.chat_password
  })
}
