# GCP Project and Provider
variable "project_id" { type = string }
variable "region"     { type = string; default = "us-central1" }

provider "google" {
  project = var.project_id
  region  = var.region
}

# 1. Cloud SQL (PostgreSQL 15)
resource "google_sql_database_instance" "main" {
  name             = "code-surgery-db"
  database_version = "POSTGRES_15"
  region           = var.region
  settings {
    tier = "db-g1-small"
    ip_configuration {
      ipv4_enabled = true # Restrict this further in full production
    }
    backup_configuration {
      enabled = true
    }
  }
}

# 2. Cloud Tasks Queue (for async reviews)
resource "google_cloud_tasks_queue" "review_queue" {
  name     = "review-queue"
  location = var.region
  retry_config {
    max_attempts = 5
    min_backoff  = "10s"
    max_backoff  = "60s"
  }
}

# 3. Cloud Run Service (Backend API)
resource "google_cloud_run_v2_service" "backend" {
  name     = "code-surgery-api"
  location = var.region
  template {
    containers {
      image = "us-central1-docker.pkg.dev/${var.project_id}/code-surgery/backend:latest"
      env {
        name = "DATABASE_URL"
        value = "postgresql://app:pass@localhost/codesurgerybot"
      }
    }
  }
}

# 4. Artifact Registry
resource "google_artifact_registry_repository" "repo" {
  location      = var.region
  repository_id = "code-surgery"
  description   = "Docker images for Code Surgery Bot"
  format        = "DOCKER"
}
