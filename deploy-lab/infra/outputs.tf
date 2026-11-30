output "function_url" {
  description = "Public HTTPS URL of the API."
  value       = aws_lambda_function_url.api.function_url
}

output "ecr_repository_url" {
  description = "Push images here."
  value       = aws_ecr_repository.api.repository_url
}

output "github_deploy_role_arn" {
  description = "Put this in the GitHub repository variable AWS_DEPLOY_ROLE_ARN."
  value       = var.github_repo == "" ? null : aws_iam_role.github_deploy[0].arn
}
