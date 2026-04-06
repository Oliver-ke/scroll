resource "aws_sns_topic" "scale_down" {
  name = "${var.project_name}-scale-down"
}

resource "aws_sns_topic_subscription" "sleeper" {
  topic_arn = aws_sns_topic.scale_down.arn
  protocol  = "lambda"
  endpoint  = aws_lambda_function.sleeper.arn
}

resource "aws_cloudwatch_metric_alarm" "inactivity" {
  alarm_name          = "${var.project_name}-inactivity"
  alarm_description   = "Triggers when no router Lambda invocations for ${var.scale_down_minutes} minutes"
  comparison_operator = "LessThanOrEqualToThreshold"
  threshold           = 0
  evaluation_periods  = var.scale_down_minutes / 5
  datapoints_to_alarm = var.scale_down_minutes / 5
  treat_missing_data  = "breaching"

  metric_name = "Invocations"
  namespace   = "AWS/Lambda"
  statistic   = "Sum"
  period      = 300

  dimensions = {
    FunctionName = aws_lambda_function.router.function_name
  }

  alarm_actions = [aws_sns_topic.scale_down.arn]
}
