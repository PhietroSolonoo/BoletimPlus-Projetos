#!/usr/bin/env bash
set -euo pipefail

TAG="${1:?Informe a tag da imagem (Build.BuildId)}"
: "${RM:?}" "${RG:?}" "${LOCATION:?}"
: "${ACR_LOGIN_SERVER:?}" "${ACR_USERNAME:?}" "${ACR_PASSWORD:?}"
: "${DB_HOST:?}" "${DB_USER:?}" "${DB_PASSWORD:?}"
: "${JWT_SECRET:?}"
JWT_ISSUER="${JWT_ISSUER:-boletim-plus}"
OLLAMA_MODEL="${OLLAMA_MODEL:-qwen2.5:1.5b}"
ACI="aci-api-java-boletimplus"

YAML=$(mktemp)
trap 'rm -f "$YAML"' EXIT
cat > "$YAML" <<EOF
apiVersion: 2021-10-01
location: $LOCATION
name: $ACI
type: Microsoft.ContainerInstance/containerGroups
properties:
  osType: Linux
  restartPolicy: Always
  imageRegistryCredentials:
  - server: '$ACR_LOGIN_SERVER'
    username: '$ACR_USERNAME'
    password: '$ACR_PASSWORD'
  ipAddress:
    type: Public
    dnsNameLabel: 'api-java-boletimplus-${RM}'
    ports:
    - protocol: TCP
      port: 8080
  containers:
  - name: api
    properties:
      image: '$ACR_LOGIN_SERVER/boletimplus-java:$TAG'
      ports:
      - port: 8080
      resources:
        requests:
          cpu: 1
          memoryInGB: 1.5
      environmentVariables:
      - name: DB_URL
        value: 'jdbc:oracle:thin:@//$DB_HOST:1521/FREEPDB1'
      - name: DB_USER
        value: '$DB_USER'
      - name: DB_PASSWORD
        secureValue: '$DB_PASSWORD'
      - name: JWT_SECRET
        secureValue: '$JWT_SECRET'
      - name: JWT_ISSUER
        value: '$JWT_ISSUER'
      - name: RABBITMQ_HOST
        value: localhost
      - name: OLLAMA_BASE_URL
        value: 'http://localhost:11434'
      - name: OLLAMA_MODEL
        value: '$OLLAMA_MODEL'
  - name: rabbitmq
    properties:
      image: '$ACR_LOGIN_SERVER/rabbitmq:4-management'
      resources:
        requests:
          cpu: 0.5
          memoryInGB: 1
  - name: ollama
    properties:
      image: '$ACR_LOGIN_SERVER/ollama:latest'
      resources:
        requests:
          cpu: 1.5
          memoryInGB: 3
EOF

az container delete -g "$RG" -n "$ACI" --yes -o none || true
az container create -g "$RG" --file "$YAML" -o none

echo "API Java: http://$(az container show -g "$RG" -n "$ACI" --query ipAddress.fqdn -o tsv):8080/swagger-ui.html"
