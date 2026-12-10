#!/usr/bin/env bash
# One-time Google Cloud setup so the GitHub Action can read GA4 with no key file.
#
# GitHub Actions gets a short-lived OIDC token, Google exchanges it for
# credentials of a read-only service account, and only this repository is
# allowed to do that. Nothing secret is stored in GitHub for GA4.
#
# Run in Google Cloud Shell. Afterwards, add the service account e-mail as a
# Viewer on the GA4 property (Admin > Property access management).
set -euo pipefail

PROJECT=rl-intro-dashboard
REPO=quikfox-dev/rl-intro-project
SA=ga4-dashboard-reader

gcloud config set project "$PROJECT"
gcloud services enable analyticsdata.googleapis.com iamcredentials.googleapis.com sts.googleapis.com

gcloud iam service-accounts create "$SA" --display-name="GA4 dashboard reader (read-only)"

gcloud iam workload-identity-pools create github \
  --location=global --display-name="GitHub Actions"

gcloud iam workload-identity-pools providers create-oidc rl-intro-project \
  --location=global --workload-identity-pool=github \
  --issuer-uri=https://token.actions.githubusercontent.com \
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
  --attribute-condition="assertion.repository=='${REPO}'"

PN=$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')

gcloud iam service-accounts add-iam-policy-binding "${SA}@${PROJECT}.iam.gserviceaccount.com" \
  --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/projects/${PN}/locations/global/workloadIdentityPools/github/attribute.repository/${REPO}"

echo "GCP_WIF_PROVIDER=projects/${PN}/locations/global/workloadIdentityPools/github/providers/rl-intro-project"
echo "GCP_SERVICE_ACCOUNT=${SA}@${PROJECT}.iam.gserviceaccount.com"
