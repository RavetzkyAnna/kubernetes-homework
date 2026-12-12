#!/usr/bin/env bash
set -euo pipefail

RELEASE_NAME="x5nk3phw"
CHART_PATH="./helm/x5nk3phw"
NAMESPACE="x5nk3p"

if ! command -v helm &> /dev/null; then
  echo "HIBA: A Helm nincs telepitve!"
  exit 1
fi

echo "Helm chart validalasa..."
helm lint "${CHART_PATH}"

echo "Alkalmazas telepitese / frissitese a '${NAMESPACE}' namespace-be..."
helm upgrade --install "${RELEASE_NAME}" "${CHART_PATH}" \
  --namespace "${NAMESPACE}" \
  --create-namespace

echo "Helm release allapota:"
helm status "${RELEASE_NAME}" -n "${NAMESPACE}"
