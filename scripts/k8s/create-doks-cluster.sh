#!/usr/bin/env bash
# Create a 2-node DigitalOcean Kubernetes cluster with ingress-nginx and metrics-server.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: [CLUSTER_NAME=..] [REGION=..] [LETSENCRYPT_EMAIL=..] scripts/k8s/create-doks-cluster.sh

Creates a DOKS cluster (2 x s-2vcpu-4gb), saves its kubeconfig context, installs
ingress-nginx (creates a DO load balancer) and metrics-server (needed by the HPAs),
then prints the load balancer IP and a suggested APP_HOST (<ip>.nip.io).

Env:
  CLUSTER_NAME           default: workplace-assistant
  REGION                 default: nyc1   (list: doctl kubernetes options regions)
  NODE_SIZE              default: s-2vcpu-4gb
  NODE_COUNT             default: 2
  K8S_VERSION            default: latest
  INGRESS_NGINX_VERSION  default: controller-v1.12.1
  METRICS_SERVER_VERSION default: v0.7.2
  LETSENCRYPT_EMAIL      optional; if set, installs cert-manager + ClusterIssuer letsencrypt-prod
  CERT_MANAGER_VERSION   default: v1.16.2

Requires: doctl (authenticated: doctl auth init), kubectl.
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi

CLUSTER_NAME="${CLUSTER_NAME:-workplace-assistant}"
REGION="${REGION:-nyc1}"
NODE_SIZE="${NODE_SIZE:-s-2vcpu-4gb}"
NODE_COUNT="${NODE_COUNT:-2}"
# Cluster autoscaler bounds. New DigitalOcean accounts are capped at 3 droplets;
# ask DigitalOcean support to raise the limit before setting MAX_NODES higher.
MAX_NODES="${MAX_NODES:-3}"
K8S_VERSION="${K8S_VERSION:-latest}"
INGRESS_NGINX_VERSION="${INGRESS_NGINX_VERSION:-controller-v1.12.1}"
METRICS_SERVER_VERSION="${METRICS_SERVER_VERSION:-v0.7.2}"
CERT_MANAGER_VERSION="${CERT_MANAGER_VERSION:-v1.16.2}"
LETSENCRYPT_EMAIL="${LETSENCRYPT_EMAIL:-}"

for bin in doctl kubectl; do
  command -v "$bin" >/dev/null || { echo "error: $bin not found" >&2; exit 1; }
done

if doctl kubernetes cluster get "$CLUSTER_NAME" >/dev/null 2>&1; then
  echo ">>> cluster ${CLUSTER_NAME} already exists; reusing it (enabling node autoscaling ${NODE_COUNT}-${MAX_NODES})"
  POOL_ID="$(doctl kubernetes cluster node-pool list "$CLUSTER_NAME" --format ID --no-header | head -1)"
  doctl kubernetes cluster node-pool update "$CLUSTER_NAME" "$POOL_ID" \
    --auto-scale --min-nodes "$NODE_COUNT" --max-nodes "$MAX_NODES" >/dev/null
else
  echo ">>> creating cluster ${CLUSTER_NAME} in ${REGION} (${NODE_COUNT} x ${NODE_SIZE})"
  doctl kubernetes cluster create "$CLUSTER_NAME" \
    --region "$REGION" \
    --version "$K8S_VERSION" \
    --node-pool "name=${CLUSTER_NAME}-pool;size=${NODE_SIZE};count=${NODE_COUNT};auto-scale=true;min-nodes=${NODE_COUNT};max-nodes=${MAX_NODES}" \
    --wait
fi

echo ">>> saving kubeconfig"
doctl kubernetes cluster kubeconfig save "$CLUSTER_NAME"
kubectl get nodes -o wide

echo ">>> installing metrics-server ${METRICS_SERVER_VERSION}"
kubectl apply -f "https://github.com/kubernetes-sigs/metrics-server/releases/download/${METRICS_SERVER_VERSION}/components.yaml"

echo ">>> installing ingress-nginx ${INGRESS_NGINX_VERSION} (DigitalOcean provider manifest)"
kubectl apply -f "https://raw.githubusercontent.com/kubernetes/ingress-nginx/${INGRESS_NGINX_VERSION}/deploy/static/provider/do/deploy.yaml"
kubectl -n ingress-nginx rollout status deployment/ingress-nginx-controller --timeout=300s

# New DOKS clusters get a REGIONAL_NETWORK load balancer, which passes packets straight
# through and never sends a PROXY header. The upstream DO manifest still turns PROXY
# protocol on in nginx, so every request would hang. Turn it off on both sides.
kubectl -n ingress-nginx patch configmap ingress-nginx-controller --type merge \
  -p '{"data":{"use-proxy-protocol":"false"}}'
kubectl -n ingress-nginx annotate svc ingress-nginx-controller \
  service.beta.kubernetes.io/do-loadbalancer-enable-proxy-protocol- >/dev/null 2>&1 || true
kubectl -n ingress-nginx rollout restart deployment/ingress-nginx-controller
kubectl -n ingress-nginx rollout status deployment/ingress-nginx-controller --timeout=300s

echo ">>> waiting for the load balancer IP (can take a few minutes)"
LB_IP=""
for _ in $(seq 1 60); do
  LB_IP="$(kubectl -n ingress-nginx get svc ingress-nginx-controller \
    -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || true)"
  [[ -n "$LB_IP" ]] && break
  sleep 10
done
if [[ -z "$LB_IP" ]]; then
  echo "error: load balancer IP not assigned yet; re-run later or check: kubectl -n ingress-nginx get svc" >&2
  exit 1
fi
APP_HOST="${APP_HOST:-${LB_IP}.nip.io}"

# Do NOT set service.beta.kubernetes.io/do-loadbalancer-hostname here: it replaces the
# Service's status IP with a hostname, and with a network LB the nodes then drop the
# traffic addressed to the LB IP (every request times out).

if [[ -n "$LETSENCRYPT_EMAIL" ]]; then
  echo ">>> installing cert-manager ${CERT_MANAGER_VERSION}"
  kubectl apply -f "https://github.com/cert-manager/cert-manager/releases/download/${CERT_MANAGER_VERSION}/cert-manager.yaml"
  kubectl -n cert-manager rollout status deployment/cert-manager-webhook --timeout=300s
  kubectl apply -f - <<EOF
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: ${LETSENCRYPT_EMAIL}
    privateKeySecretRef:
      name: letsencrypt-prod-account-key
    solvers:
      - http01:
          ingress:
            ingressClassName: nginx
EOF
  echo "cert-manager ready: the web Ingress requests a certificate for ${APP_HOST} on deploy"
fi

cat <<EOF

Cluster ready.
  Load balancer IP : ${LB_IP}
  Suggested host   : ${APP_HOST}

Next:
  export APP_HOST=${APP_HOST}
  GHCR_OWNER=<you> TAG=<tag> scripts/k8s/deploy.sh
EOF
