#!/usr/bin/env bash
set -euo pipefail

: "${RM:?Defina RM (ex.: export RM=rm555555)}"
: "${ORACLE_PASSWORD:?Defina ORACLE_PASSWORD}"
: "${DB_PASSWORD:?Defina DB_PASSWORD}"

LOCATION="${LOCATION:-chilecentral}"
RG="rg-boletimplus-gs"
ACR="${ACR:-acrboletimplusgs}"
DB_USER="boletim"
ACI_DB="aci-oracle-boletimplus"
ACI_JAVA="aci-api-java-boletimplus"
ACI_DOTNET="aci-api-dotnet-boletimplus"
PLACEHOLDER="mcr.microsoft.com/azuredocs/aci-helloworld:latest"

cd "$(dirname "$0")/.."

echo ">> Providers"
az provider register --namespace Microsoft.ContainerRegistry --wait
az provider register --namespace Microsoft.ContainerInstance --wait

echo ">> Resource Group"
az group create -n "$RG" -l "$LOCATION" -o none

echo ">> Azure Container Registry"
az acr create -g "$RG" -n "$ACR" -l "$LOCATION" --sku Basic --admin-enabled true -o none
ACR_SERVER=$(az acr show -n "$ACR" --query loginServer -o tsv)
ACR_USER=$(az acr credential show -n "$ACR" --query username -o tsv)
ACR_PASS=$(az acr credential show -n "$ACR" --query "passwords[0].value" -o tsv)

echo ">> Imagens de apoio da API Java (RabbitMQ e Ollama)"
az acr import -n "$ACR" --source docker.io/library/rabbitmq:4-management --image rabbitmq:4-management --force
az acr import -n "$ACR" --source docker.io/ollama/ollama:latest --image ollama:latest --force

echo ">> Imagem do Oracle com DDL e DML"
az acr login -n "$ACR"
docker build -t "$ACR_SERVER/boletimplus-oracle:1" -f dockerfiles/Dockerfile.oracle .
docker push "$ACR_SERVER/boletimplus-oracle:1"

echo ">> ACI do Oracle"
az container create -g "$RG" -n "$ACI_DB" -l "$LOCATION" \
  --image "$ACR_SERVER/boletimplus-oracle:1" \
  --registry-login-server "$ACR_SERVER" --registry-username "$ACR_USER" --registry-password "$ACR_PASS" \
  --os-type Linux --cpu 2 --memory 4 \
  --ip-address Public --ports 1521 --dns-name-label "oracle-boletimplus-${RM}" \
  --environment-variables APP_USER="$DB_USER" \
  --secure-environment-variables ORACLE_PASSWORD="$ORACLE_PASSWORD" APP_USER_PASSWORD="$DB_PASSWORD" \
  --restart-policy Always -o none

echo ">> Aguardando o Oracle criar as tabelas"
for i in $(seq 1 60); do
  if az container logs -g "$RG" -n "$ACI_DB" 2>/dev/null | grep -q "DATABASE IS READY TO USE"; then
    echo "Oracle pronto"
    break
  fi
  if [ "$i" -eq 60 ]; then
    echo "Oracle não ficou pronto em 20 min. Veja: az container logs -g $RG -n $ACI_DB" >&2
    exit 1
  fi
  sleep 20
done

echo ">> ACIs das APIs (imagem provisória até a primeira Release)"
az container create -g "$RG" -n "$ACI_JAVA" -l "$LOCATION" \
  --image "$PLACEHOLDER" --os-type Linux --cpu 1 --memory 1.5 \
  --ip-address Public --ports 80 8080 --dns-name-label "api-java-boletimplus-${RM}" \
  --restart-policy Always -o none

az container create -g "$RG" -n "$ACI_DOTNET" -l "$LOCATION" \
  --image "$PLACEHOLDER" --os-type Linux --cpu 1 --memory 1.5 \
  --ip-address Public --ports 80 8080 --dns-name-label "api-dotnet-boletimplus-${RM}" \
  --restart-policy Always -o none

DB_HOST=$(az container show -g "$RG" -n "$ACI_DB" --query ipAddress.fqdn -o tsv)

echo
echo "Valores para o Variable Group vg-boletimplus:"
echo "  RM               = $RM"
echo "  LOCATION         = $LOCATION"
echo "  RG               = $RG"
echo "  ACR_LOGIN_SERVER = $ACR_SERVER"
echo "  ACR_USERNAME     = $ACR_USER"
echo "  ACR_PASSWORD     = (rode: az acr credential show -n $ACR --query \"passwords[0].value\" -o tsv)"
echo "  DB_HOST          = $DB_HOST"
echo "  DB_USER          = $DB_USER"
echo
echo "SQL Developer: $DB_HOST:1521/FREEPDB1 (usuário $DB_USER)"
