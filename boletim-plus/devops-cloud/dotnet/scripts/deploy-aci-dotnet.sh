#!/usr/bin/env bash
set -euo pipefail

TAG="${1:?Informe a tag da imagem (Build.BuildId)}"
: "${RM:?}" "${RG:?}" "${LOCATION:?}"
: "${ACR_LOGIN_SERVER:?}" "${ACR_USERNAME:?}" "${ACR_PASSWORD:?}"
: "${DB_HOST:?}" "${DB_USER:?}" "${DB_PASSWORD:?}"
: "${JWT_SECRET:?}"
JWT_ISSUER="${JWT_ISSUER:-boletim-plus}"
ACI="aci-api-dotnet-boletimplus"

az container delete -g "$RG" -n "$ACI" --yes -o none || true
az container create -g "$RG" -n "$ACI" -l "$LOCATION" \
  --image "$ACR_LOGIN_SERVER/boletimplus-dotnet:$TAG" \
  --registry-login-server "$ACR_LOGIN_SERVER" --registry-username "$ACR_USERNAME" --registry-password "$ACR_PASSWORD" \
  --os-type Linux --cpu 1 --memory 1.5 \
  --ip-address Public --ports 8080 --dns-name-label "api-dotnet-boletimplus-${RM}" \
  --environment-variables JWT_ISSUER="$JWT_ISSUER" \
  --secure-environment-variables JWT_SECRET="$JWT_SECRET" \
    "ConnectionStrings__Oracle=User Id=$DB_USER;Password=$DB_PASSWORD;Data Source=$DB_HOST:1521/FREEPDB1" \
  --restart-policy Always -o none

echo "API .NET: http://$(az container show -g "$RG" -n "$ACI" --query ipAddress.fqdn -o tsv):8080/swagger"
