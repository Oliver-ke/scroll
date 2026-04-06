resource "aws_cloudfront_distribution" "app" {
  enabled         = true
  comment         = "${var.project_name} - Content app"
  is_ipv6_enabled = true

  # Default origin: Lambda Function URL (router)
  origin {
    domain_name = trimsuffix(replace(aws_lambda_function_url.router.function_url, "https://", ""), "/")
    origin_id   = "lambda-router"

    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  default_cache_behavior {
    target_origin_id       = "lambda-router"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods         = ["GET", "HEAD"]

    cache_policy_id          = aws_cloudfront_cache_policy.no_cache.id
    origin_request_policy_id = aws_cloudfront_origin_request_policy.forward_all.id

    compress = true
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

resource "aws_cloudfront_cache_policy" "no_cache" {
  name        = "${var.project_name}-no-cache"
  default_ttl = 0
  max_ttl     = 0
  min_ttl     = 0

  parameters_in_cache_key_and_forwarded_to_origin {
    cookies_config {
      cookie_behavior = "none"
    }
    headers_config {
      header_behavior = "none"
    }
    query_strings_config {
      query_string_behavior = "none"
    }
  }
}

resource "aws_cloudfront_origin_request_policy" "forward_all" {
  name = "${var.project_name}-forward-all"

  cookies_config {
    cookie_behavior = "all"
  }
  headers_config {
    # Don't forward viewer headers — the Lambda router doesn't need them,
    # and forwarding auth-related headers causes Lambda Function URLs to reject requests.
    header_behavior = "none"
  }
  query_strings_config {
    query_string_behavior = "all"
  }
}
