# ── GCP Terraform Infrastructure ─────────────────────────────────────────────

# Cloud Run: Backend
resource "google_cloud_run_v2_service" "backend" {
  name     = "code-surgery-api"
  location = var.region

  template {
    containers {
      image = "us-central1-docker.pkg.dev/${var.project_id}/code-surgery/backend:latest"
      
      # Pull secrets from Secret Manager automatically
      env {
        name = "GITHUB_APP_PRIVATE_KEY"
        value_source {
          secret_key_ref {
            secret  = "github-app-private-key"
            version = "latest"
          }
        }
      }
      env {
        name = "GEMINI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = "gemini-api-key"
            version = "latest"
          }
        }
      }
      env {
        name = "HF_TOKEN"
        value_source {
          secret_key_ref {
            secret  = "hf-token"
            version = "latest"
          }
        }
      }
    }
  }
}

# Cloud Tasks Queue
resource "google_cloud_tasks_queue" "review_queue" {
  name     = "review-queue"
  location = var.region
}
