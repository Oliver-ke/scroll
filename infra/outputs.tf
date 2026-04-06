output "ecr_repository_url" {
  description = "ECR repository URL for Docker pushes"
  value       = aws_ecr_repository.app.repository_url
}

output "lambda_function_url" {
  description = "Lambda Function URL (direct access, bypasses CloudFront)"
  value       = aws_lambda_function_url.router.function_url
}

output "cloudfront_url" {
  description = "CloudFront distribution URL"
  value       = "https://${aws_cloudfront_distribution.app.domain_name}"
}

output "ecs_cluster" {
  description = "ECS cluster name"
  value       = aws_ecs_cluster.main.name
}

output "ecs_service" {
  description = "ECS service name"
  value       = aws_ecs_service.app.name
}

output "s3_data_bucket" {
  description = "S3 bucket for Litestream + content"
  value       = aws_s3_bucket.data.id
}
