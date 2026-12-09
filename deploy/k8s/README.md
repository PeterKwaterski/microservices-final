# Kubernetes deployment (DigitalOcean DOKS)

Plain manifests + Kustomize. `base/` is cloud-agnostic; `overlays/digitalocean/` only sets
image names (GHCR), the `do-block-storage` storage class and the public host.

```
deploy/k8s/
  base/                     namespace, 6 Postgres StatefulSets, Redpanda + kafka-init Job,
                            10 app Deployments, Prometheus/Grafana/Jaeger/OTel, Ingress, HPAs
    app-config.env          non-secret config (ConfigMap app-config)
    secret.example.env      every secret key -> copy to secrets.env (gitignored)
    files/                  COPIES of infrastructure/database/*-init, redpanda/init-topics.sh and
                            observability configs (kustomize cannot read files outside its root;
                            keep them in sync)
  overlays/digitalocean/    images, storage class, APP_HOST replacement, Auth0 values
scripts/k8s/                build-and-push.sh, create-doks-cluster.sh, deploy.sh
```

## Cost (approx., per month)

| Item | Cost |
|---|---|
| DOKS control plane | free |
| 2 x s-2vcpu-4gb nodes (autoscales to 3 under load) | 2 x $24 = $48, +$0.036/h for the third node while it runs |
| Load balancer (ingress-nginx) | ~$12 |
| 7 block volumes (8 GiB total) | ~$1 |
| **Total** | **~$61-65** |

The GitHub Student Developer Pack includes $200 DigitalOcean credit (about 3 months of this setup).
Delete the cluster when you are not demoing (see Teardown).

## Prerequisites

- `doctl` (`doctl auth init` with a DO API token), `kubectl`, `docker` with buildx, `gh`.
- GHCR login with package scopes:
  ```bash
  gh auth refresh -s write:packages,read:packages
  gh auth token | docker login ghcr.io -u <github-user> --password-stdin
  ```

## Steps

1. **Create the cluster** (installs ingress-nginx + metrics-server, prints the LB IP):
   ```bash
   REGION=nyc1 LETSENCRYPT_EMAIL=you@example.com scripts/k8s/create-doks-cluster.sh
   export APP_HOST=<lb-ip>.nip.io
   ```
   `LETSENCRYPT_EMAIL` is optional; it installs cert-manager and a `letsencrypt-prod`
   ClusterIssuer. Then uncomment `cert-manager.io/cluster-issuer` on both Ingresses in
   `base/ingress.yaml`. Without it, ingress-nginx serves a self-signed cert (browser warning).
   HTTPS is effectively required: the Auth0 SPA SDK, Google OAuth and Microsoft Graph
   webhooks all refuse plain HTTP on a non-localhost host. (nip.io shares Let's Encrypt rate
   limits with everyone; if issuance fails, use your own domain pointing at the LB IP.)

2. **Build and push images** (linux/amd64):
   ```bash
   GHCR_OWNER=<github-user> TAG=v1 scripts/k8s/build-and-push.sh
   ```
   Either make the 8 packages public (GitHub -> Packages -> settings) or pass
   `GHCR_TOKEN` (read:packages) to deploy.sh so it creates the `ghcr-pull` secret.

3. **Configure**
   ```bash
   cp deploy/k8s/base/secret.example.env deploy/k8s/base/secrets.env   # fill every value
   $EDITOR deploy/k8s/overlays/digitalocean/app-config.env             # Auth0 domain/audience/client id
   ```
   DB passwords are embedded in `user:pass@host` URLs, so avoid `@ / : ?` in them
   (`openssl rand -hex 24` is safe).

4. **Deploy**
   ```bash
   GHCR_OWNER=<github-user> TAG=v1 APP_HOST=$APP_HOST \
     GHCR_TOKEN=$(gh auth token) scripts/k8s/deploy.sh
   ```
   deploy.sh writes `overlays/digitalocean/app-host.env`, pins owner/tag through a temporary
   wrapper kustomization, runs `kubectl apply -k`, re-runs the `kafka-init` Job and waits
   for all rollouts. To apply by hand instead: set `newName`/`newTag` in the overlay's
   `images:`, create `app-host.env` from the example, then
   `kubectl apply -k deploy/k8s/overlays/digitalocean`.

## Public routes

| Path | Backend |
|---|---|
| `/` | frontend:3000 (SPA, `/env.js` runtime config) |
| `/api/*` | api-gateway:8000 (`/api` prefix stripped) |
| `/webhooks/microsoft/graph`, `/webhooks/google/pubsub` | email-sync:8001 |
| `/webhooks/microsoft/teams` | teams-sync:8006 |
| `/webhooks/github` | github-service:8007 |

The frontend reads `PUBLIC_*` at **runtime** from `/env.js` (served by its Bun server from
the ConfigMap), so the image does not need rebuilding per environment.

## OAuth / provider settings to update (replace `<APP_HOST>`)

- **Auth0** (SPA application): Allowed Callback URLs, Allowed Logout URLs and Allowed Web
  Origins: `https://<APP_HOST>`. The API audience is unchanged.
- **Google Cloud OAuth client**: Authorized redirect URI
  `https://<APP_HOST>/api/accounts/google/callback`; JavaScript origin `https://<APP_HOST>`.
  Gmail push: point the Pub/Sub push subscription at `https://<APP_HOST>/webhooks/google/pubsub`.
- **Microsoft Entra app**: Web redirect URI `https://<APP_HOST>/api/accounts/microsoft/callback`.
  Graph subscriptions use `https://<APP_HOST>/webhooks/microsoft/graph` and
  `/webhooks/microsoft/teams` automatically (via `WEBHOOK_PUBLIC_BASE_URL`).
- **GitHub OAuth app**: Authorization callback URL
  `https://<APP_HOST>/api/accounts/github/callback`; repository webhooks to
  `https://<APP_HOST>/webhooks/github` with `GITHUB_WEBHOOK_SECRET`.

## Scaling and load testing

`api-gateway` and `email-api` (1-8 replicas) and `connection-service` (1-6) have HPAs at 70%
of their CPU request. Requests (300m / 200m) are sized to real per-pod usage, so extra replicas
that don't fit go Pending and the DigitalOcean cluster autoscaler adds a node (pool: 2-3 nodes;
new accounts are capped at 3 droplets, raise `MAX_NODES` after DigitalOcean lifts the limit).
The extra node is removed again roughly 10 minutes after the load stops.
`email-sync`, `teams-sync` and `agent-orchestrator` run Kafka consumers and background loops
and must stay at 1 replica.

```bash
kubectl -n workplace-assistant get hpa -w          # terminal 1
kubectl -n workplace-assistant top pods            # metrics-server check
# terminal 2: authenticated ramp (1 -> 100 users) through the public ingress
uv run scripts/loadtest/loadtest.py --base-url https://<APP_HOST>/api \
  --token-file e2e/.auth/token.json --label cloud-hpa --out docs/perf
```
Manual scaling: `kubectl -n workplace-assistant scale deploy/teams-api --replicas=2`.

Prometheus discovers service pods through the Kubernetes API (read-only Role in this namespace),
so every replica the HPA adds is scraped and `/admin/statistics` counts all of them.

## Observability

```bash
kubectl -n workplace-assistant port-forward svc/grafana 3001:3000      # http://localhost:3001
kubectl -n workplace-assistant port-forward svc/jaeger 16686:16686     # http://localhost:16686
kubectl -n workplace-assistant port-forward svc/prometheus 9090:9090
```

## Troubleshooting

- `kubectl -n workplace-assistant get pods`, `kubectl logs deploy/<name>`.
- Init scripts only run on an empty volume. To re-init a DB, delete its PVC
  (`kubectl delete pvc data-email-db-0`) and the pod.
- `kubectl top` fails -> metrics-server not ready; check `kubectl -n kube-system logs deploy/metrics-server`.

## Teardown

```bash
kubectl delete namespace workplace-assistant          # app + PVCs (volumes are deleted)
doctl kubernetes cluster delete workplace-assistant --dangerous   # cluster, nodes, LB and volumes
doctl compute volume list   # confirm nothing is left billing
doctl compute load-balancer list
```
