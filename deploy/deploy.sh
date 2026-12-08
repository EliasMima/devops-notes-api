#!/usr/bin/env bash
set -euo pipefail
SHA="$1"; BUCKET="$2"
export HOME=/root AWS_DEFAULT_REGION=eu-west-1
APP_DIR=/home/ec2-user/app
REGISTRY="$(aws sts get-caller-identity --query Account --output text).dkr.ecr.${AWS_DEFAULT_REGION}.amazonaws.com"

aws s3 cp "s3://${BUCKET}/deploy/${SHA}/docker-compose.yml" "${APP_DIR}/docker-compose.yml"
aws s3 cp "s3://${BUCKET}/deploy/${SHA}/schema.sql" "${APP_DIR}/schema.sql"
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"

cd "$APP_DIR"
export IMAGE="${REGISTRY}/dev/devops-notes:${SHA}"
docker compose pull
docker compose up -d

for i in $(seq 1 30); do
  if curl -fs http://localhost:8000/health >/dev/null; then
    echo "healthy, deployed ${SHA}"
    docker image prune -f >/dev/null
    exit 0
  fi
  sleep 2
done
echo "health check failed"
docker compose logs app --tail 30
exit 1