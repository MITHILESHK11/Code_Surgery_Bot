#!/bin/bash
# 🚀 Code Surgery Bot — GCP One-Click Deployer

PROJECT_ID="your-gcp-project-id"
REGION="us-central1"

echo "🔭 Starting GCP Deployment for Code Surgery Bot..."

# 1. Enable APIs
gcloud services enable run.googleapis.com cloudtasks.googleapis.com secretmanager.googleapis.com artifactregistry.googleapis.com --project=$PROJECT_ID

# 2. Create Artifact Registry
gcloud artifacts repositories create code-surgery --repository-format=docker --location=$REGION --project=$PROJECT_ID

# 3. Build & Push Backend
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/code-surgery/backend:latest ./backend
docker push $REGION-docker.pkg.dev/$PROJECT_ID/code-surgery/backend:latest

# 4. Build & Push Worker
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/code-surgery/worker:latest ./worker
docker push $REGION-docker.pkg.dev/$PROJECT_ID/code-surgery/worker:latest

# 5. Apply Infrastructure
cd infrastructure
terraform init
terraform apply -var="project_id=$PROJECT_ID" -auto-approve

echo "✅ Deployment Complete!"
echo "Backend URL: $(gcloud run services describe code-surgery-api --region=$REGION --format='value(status.url)')"
