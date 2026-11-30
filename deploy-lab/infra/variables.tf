variable "region" {
  description = "AWS region. ap-south-1 is Mumbai."
  type        = string
  default     = "ap-south-1"
}

variable "name" {
  description = "Name for the ECR repository, Lambda function and related resources."
  type        = string
  default     = "churn-api"
}

variable "image_tag" {
  description = "Tag of the image in ECR that the function runs."
  type        = string
  default     = "v1"
}

variable "memory_mb" {
  description = "Lambda memory. More memory also means more CPU and faster cold starts."
  type        = number
  default     = 1024
}

variable "max_concurrency" {
  description = "Reserved concurrency caps how many copies can run at once (a cost guard). -1 means no cap; new accounts often can't reserve any."
  type        = number
  default     = -1
}

variable "alert_email" {
  description = "If set, creates a monthly AWS budget of 1 USD that emails this address at 80% of it."
  type        = string
  default     = ""
}

variable "github_repo" {
  description = "owner/repo allowed to deploy from GitHub Actions via OIDC (no stored AWS keys). Empty = skip."
  type        = string
  default     = ""
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub OIDC identity provider. Set false if your account already has one."
  type        = bool
  default     = true
}
