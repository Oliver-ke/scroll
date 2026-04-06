# --- Router Lambda (Function URL — wakes ECS or redirects to Fargate) ---

data "archive_file" "router" {
  type        = "zip"
  source_file = "${path.module}/lambda/router.py"
  output_path = "${path.module}/.build/router.zip"
}

resource "aws_lambda_function" "router" {
  function_name    = "${var.project_name}-router"
  role             = aws_iam_role.lambda.arn
  handler          = "router.handler"
  runtime          = "python3.12"
  timeout          = 15
  filename         = data.archive_file.router.output_path
  source_code_hash = data.archive_file.router.output_base64sha256

  environment {
    variables = {
      ECS_CLUSTER = aws_ecs_cluster.main.name
      ECS_SERVICE = aws_ecs_service.app.name
      APP_PORT    = tostring(var.container_port)
    }
  }
}

resource "aws_lambda_function_url" "router" {
  function_name      = aws_lambda_function.router.function_name
  authorization_type = "NONE"
}

resource "aws_lambda_permission" "router_public_url" {
  statement_id           = "AllowPublicFunctionUrl"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.router.function_name
  principal              = "*"
  function_url_auth_type = "NONE"
}

resource "aws_lambda_permission" "router_public_invoke" {
  statement_id  = "AllowPublicInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.router.function_name
  principal     = "*"
}

# --- Sleeper Lambda (CloudWatch alarm → sets desired_count = 0) ---

data "archive_file" "sleeper" {
  type        = "zip"
  source_file = "${path.module}/lambda/sleeper.py"
  output_path = "${path.module}/.build/sleeper.zip"
}

resource "aws_lambda_function" "sleeper" {
  function_name    = "${var.project_name}-sleeper"
  role             = aws_iam_role.lambda.arn
  handler          = "sleeper.handler"
  runtime          = "python3.12"
  timeout          = 15
  filename         = data.archive_file.sleeper.output_path
  source_code_hash = data.archive_file.sleeper.output_base64sha256

  environment {
    variables = {
      ECS_CLUSTER = aws_ecs_cluster.main.name
      ECS_SERVICE = aws_ecs_service.app.name
    }
  }
}

resource "aws_lambda_permission" "sleeper_sns" {
  statement_id  = "AllowSNSInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.sleeper.function_name
  principal     = "sns.amazonaws.com"
  source_arn    = aws_sns_topic.scale_down.arn
}
