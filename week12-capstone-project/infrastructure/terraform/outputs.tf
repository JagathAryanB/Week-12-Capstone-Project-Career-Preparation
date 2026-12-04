output "vpc_id" {
  value = aws_vpc.taskflow_vpc.id
}

output "uploads_bucket" {
  value = aws_s3_bucket.uploads.bucket
}

output "backend_ecr_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "frontend_ecr_url" {
  value = aws_ecr_repository.frontend.repository_url
}

output "postgres_endpoint" {
  value     = aws_db_instance.postgres.endpoint
  sensitive = true
}

