#!/usr/bin/env bash
# BidPilot Azure deploy, ProcureAI pattern: Container Apps (scale-to-zero) + Job for ingest,
# Static Web Apps Free, image from ghcr, secrets in Key Vault via one user-assigned identity.
#
# Run from the repo root on the Mac, step by step:
#   ./deploy/azure.sh infra      # RG, identity, Key Vault, SWA
#   ./deploy/azure.sh secrets    # mongodb-uri / anthropic-api-key from .env.atlas / .env, fresh secret-key
#                                # sentry-dsn is set by hand: az keyvault secret set --vault-name kv-bidpilot7392 -n sentry-dsn --value <dsn>
#   ./deploy/azure.sh app        # backend Container App
#   ./deploy/azure.sh job        # scheduled ingest job
#   ./deploy/azure.sh frontend   # build + swa deploy
#   ./deploy/azure.sh smoke      # /health/ready, /auth/demo
#   ./deploy/azure.sh sentry     # add sentry-dsn to an app + job created before Sentry
#   ./deploy/azure.sh update     # new image tag on app + job (IMAGE_TAG=<sha>)
#
# Never prints secret values.
set -euo pipefail

RG=${RG:-rg-bidpilot}
LOC=${LOC:-germanywestcentral}
SWA_LOC=${SWA_LOC:-eastus2}   # SWA Free: westeurope not accepting new customers (28 Nov 2026); content is global anyway
CAE_RG=${CAE_RG:-rg-procureai}         # reuse ProcureAI's Container Apps environment + Log Analytics
KV_NAME=${KV_NAME:-kv-bidpilot7392}
ID_NAME=${ID_NAME:-id-bidpilot}
APP=${APP:-ca-bidpilot-backend}
JOB=${JOB:-caj-bidpilot-ingest}
SWA=${SWA:-swa-bidpilot}
IMAGE_REPO=ghcr.io/giorgospanagopoulos/bidpilot-backend
IMAGE_TAG=${IMAGE_TAG:-$(git rev-parse --short=7 HEAD)}
IMAGE="$IMAGE_REPO:$IMAGE_TAG"
DEMO_EMAIL=${DEMO_EMAIL:-guest@bidpilot.local}
INGEST_CRON=${INGEST_CRON:-0 6 * * *}   # UTC

cae_id()  { az containerapp env list -g "$CAE_RG" --query "[0].id" -o tsv; }
id_id()   { az identity show -g "$RG" -n "$ID_NAME" --query id -o tsv; }
kv_uri()  { az keyvault show -n "$KV_NAME" --query properties.vaultUri -o tsv | sed 's:/*$::'; }
swa_host(){ az staticwebapp show -g "$RG" -n "$SWA" --query defaultHostname -o tsv; }
app_fqdn(){ az containerapp show -g "$RG" -n "$APP" --query properties.configuration.ingress.fqdn -o tsv; }

kv_secrets() {
  local kv id; kv=$(kv_uri); id=$(id_id)
  printf '%s ' \
    "mongodb-uri=keyvaultref:$kv/secrets/mongodb-uri,identityref:$id" \
    "anthropic-api-key=keyvaultref:$kv/secrets/anthropic-api-key,identityref:$id" \
    "secret-key=keyvaultref:$kv/secrets/secret-key,identityref:$id" \
    "sentry-dsn=keyvaultref:$kv/secrets/sentry-dsn,identityref:$id"
}
SECRET_ENVS=(MONGODB_URI=secretref:mongodb-uri ANTHROPIC_API_KEY=secretref:anthropic-api-key SECRET_KEY=secretref:secret-key
  SENTRY_DSN=secretref:sentry-dsn MONGO_DB_NAME=bidpilot ENVIRONMENT=production)

infra() {
  az group create -n "$RG" -l "$LOC" -o none
  az identity create -g "$RG" -n "$ID_NAME" -l "$LOC" -o none
  az keyvault create -g "$RG" -n "$KV_NAME" -l "$LOC" --enable-rbac-authorization true -o none
  local kv_id me principal
  kv_id=$(az keyvault show -n "$KV_NAME" --query id -o tsv)
  me=$(az ad signed-in-user show --query id -o tsv)
  principal=$(az identity show -g "$RG" -n "$ID_NAME" --query principalId -o tsv)
  az role assignment create --assignee "$me" --role "Key Vault Secrets Officer" --scope "$kv_id" -o none
  az role assignment create --assignee-object-id "$principal" --assignee-principal-type ServicePrincipal \
    --role "Key Vault Secrets User" --scope "$kv_id" -o none
  az staticwebapp create -g "$RG" -n "$SWA" -l "$SWA_LOC" --sku Free -o none
  echo "infra ok. SWA: https://$(swa_host)  CAE: $(cae_id)"
}

secrets() {
  # Values come from the gitignored env files, in a subshell, never echoed.
  ( set -a; source .env.atlas; set +a
    az keyvault secret set --vault-name "$KV_NAME" -n mongodb-uri --value "$MONGODB_URI" -o none )
  # .env may hold unquoted values with spaces (cron), so read only the one key.
  ( key=$(grep -E '^ANTHROPIC_API_KEY=' .env | head -1 | cut -d= -f2- | tr -d "\"'")
    [ -n "$key" ] || { echo "ANTHROPIC_API_KEY missing in .env" >&2; exit 1; }
    az keyvault secret set --vault-name "$KV_NAME" -n anthropic-api-key --value "$key" -o none )
  az keyvault secret set --vault-name "$KV_NAME" -n secret-key \
    --value "$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')" -o none
  az keyvault secret list --vault-name "$KV_NAME" --query "[].name" -o tsv
}

app() {
  # shellcheck disable=SC2046
  az containerapp create -g "$RG" -n "$APP" --environment "$(cae_id)" \
    --image "$IMAGE" --target-port 8000 --ingress external \
    --min-replicas 0 --max-replicas 1 --cpu 1 --memory 2Gi \
    --user-assigned "$(id_id)" \
    --secrets $(kv_secrets) \
    --env-vars "${SECRET_ENVS[@]}" \
      SCHEDULER_ENABLED=false SENTRY_RELEASE="$IMAGE_TAG" \
      CORS_ORIGINS="https://$(swa_host)" \
      DEMO_EMAIL="$DEMO_EMAIL" DEMO_DAILY_DRAFTS=2 DEMO_DAILY_MATCHES=10 \
    -o none
  echo "app ok: https://$(app_fqdn)"
}

job() {
  # shellcheck disable=SC2046
  az containerapp job create -g "$RG" -n "$JOB" --environment "$(cae_id)" \
    --trigger-type Schedule --cron-expression "$INGEST_CRON" \
    --replica-timeout 1800 --replica-retry-limit 1 --parallelism 1 --replica-completion-count 1 \
    --image "$IMAGE" --cpu 1 --memory 2Gi \
    --command python --args scripts/ingest_tenders.py \
    --mi-user-assigned "$(id_id)" \
    --secrets $(kv_secrets) \
    --env-vars "${SECRET_ENVS[@]}" SCHEDULER_ENABLED=false SENTRY_RELEASE="$IMAGE_TAG" \
      INGEST_DAYS=2 INGEST_AWARDS=true \
    -o none
  echo "job ok. Manual run: az containerapp job start -g $RG -n $JOB"
}

frontend() {
  local token
  ( cd frontend && npm ci && VITE_API_BASE="https://$(app_fqdn)" VITE_DEMO_ENABLED=true npm run build )
  token=$(az staticwebapp secrets list -g "$RG" -n "$SWA" --query properties.apiKey -o tsv)
  swa deploy ./frontend/dist --env production --deployment-token "$token"
  echo "frontend ok: https://$(swa_host)"
}

smoke() {
  local base; base="https://$(app_fqdn)"
  curl -fsS --max-time 120 "$base/health" && echo
  curl -fsS --max-time 60 "$base/health/ready" && echo
  curl -fsS -o /dev/null -w "auth/demo %{http_code}\n" -X POST "$base/auth/demo"
  curl -fsS -o /dev/null -w "cors %{http_code}\n" -X OPTIONS "$base/auth/demo" \
    -H "Origin: https://$(swa_host)" -H "Access-Control-Request-Method: POST"
}

sentry() {
  # One-off for app + job created before Sentry; new ones get it from kv_secrets / SECRET_ENVS.
  local ref; ref="sentry-dsn=keyvaultref:$(kv_uri)/secrets/sentry-dsn,identityref:$(id_id)"
  az keyvault secret show --vault-name "$KV_NAME" -n sentry-dsn --query name -o none
  az containerapp secret set -g "$RG" -n "$APP" --secrets "$ref" -o none
  az containerapp job secret set -g "$RG" -n "$JOB" --secrets "$ref" -o none
  az containerapp job update -g "$RG" -n "$JOB" \
    --set-env-vars SENTRY_DSN=secretref:sentry-dsn ENVIRONMENT=production -o none
  # the app's env vars change with the next update (new revision)
  echo "sentry ok. Next: IMAGE_TAG=<sha7> $0 update"
}

update() {
  az containerapp update -g "$RG" -n "$APP" --image "$IMAGE" --revision-suffix "$IMAGE_TAG" \
    --set-env-vars SENTRY_DSN=secretref:sentry-dsn SENTRY_RELEASE="$IMAGE_TAG" -o none
  az containerapp job update -g "$RG" -n "$JOB" --image "$IMAGE" \
    --set-env-vars SENTRY_RELEASE="$IMAGE_TAG" -o none
  echo "updated to $IMAGE"
}

"${1:?usage: $0 infra|secrets|app|job|sentry|frontend|smoke|update}"
