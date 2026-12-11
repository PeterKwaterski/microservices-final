# Workplace Assistant: Final Project Report

Peter Kwaterski

- Live deployment: https://168.144.14.70.nip.io
- Repository: https://github.com/PeterKwaterski/microservices-final

## Overview

Workplace Assistant pulls messages from Gmail, Outlook, Microsoft Teams and GitHub into one place. An LLM agent sorts them, drafts replies, opens GitHub issues when someone asks for one, and writes a daily briefing. It keeps long-term memory about people and projects, and runs workflows the user writes in plain English.

It is built from 9 FastAPI services (7 codebases) behind one API gateway, in 6 domains, each with its own Postgres database. Services communicate over REST and Kafka (Redpanda), using a transactional outbox, and the system runs on DigitalOcean Kubernetes.

## Using the app

The presentation has recorded demos of each of these.

### Connecting accounts

Sign in with Auth0, connect Gmail and GitHub through OAuth, and choose which repositories the assistant may use. Tokens are encrypted in the connection service.

![Accounts page with Gmail and GitHub connected and one repository selected](report-images/accounts.png)

### Inbox and replies

New mail is sorted into Review, Needs attention and Junk. Draft-ready mail gets a reply written from the thread and memory, and the user can edit it before sending. Users can delete mail and empty Junk; the agent cannot delete anything.

<img src="report-images/reply-draft.png" alt="An email asking for a GitHub issue, with the drafted reply in the composer" width="420">

### GitHub issues

When an email or Teams message asks for an issue, a built-in workflow works out the repository from the conversation and opens the issue, once per message. The two issues below came from the email above and a follow-up in the same thread.

![Issues opened by the workflow in the selected repository](report-images/github-issues.png)

### Memory and briefing

The agent proposes facts about people and projects; they are embedded and used in later prompts, and the user can remove or correct them in plain language. A daily briefing summarises mail, Teams, GitHub and open items.

![Daily briefing](report-images/briefing.png)

### Workflows and MCP

Users write workflows in plain English with a trigger (email, Teams, GitHub, schedule or manual); the agent compiles them into tool steps, including tools from MCP servers. The list shows the built-in workflows and a user-written notification workflow.

![Workflows page](report-images/workflows.png)

### Admin and monitoring

The Admin page shows per-endpoint usage statistics for every service, read from Prometheus, and a "Reset my data" action for demos. Only accounts with the `admin:statistics` permission can open it.

![Admin page with usage statistics per service and endpoint](report-images/admin-statistics.png)

Operators also have Grafana dashboards and Jaeger traces.

![Grafana dashboard for the API gateway](report-images/grafana.png)

![Jaeger trace of a request through the gateway](report-images/jaeger-trace.png)

## Performance report

A load tester (`scripts/loadtest/loadtest.py`) sent authenticated `GET /accounts` and `GET /emails/` requests through the public TLS ingress, ramping from 1 to 100 concurrent users for 20 seconds per level. The same ramp ran twice: first with the gateway, email API and connection service fixed at one pod each, then with autoscaling on. Across 17,441 requests there were no errors.

![Throughput and p95 latency per load level, one replica versus autoscaled](report-images/load-test.png)

| Users | 1 replica req/s | p50 | p95 | Autoscaled req/s | p50 | p95 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 18 | 55 ms | 72 ms | 13 | 73 ms | 105 ms |
| 5 | 67 | 69 ms | 118 ms | 70 | 67 ms | 106 ms |
| 10 | 77 | 116 ms | 231 ms | 105 | 87 ms | 159 ms |
| 25 | 76 | 288 ms | 604 ms | 115 | 182 ms | 458 ms |
| 50 | 83 | 538 ms | 1077 ms | 101 | 313 ms | 1482 ms |
| 100 | 64 | 1115 ms | 4211 ms | 61 | 1149 ms | 4526 ms |

- Autoscaling raised peak throughput 1.39 times, from 83 to 115 requests per second.
- At 50 users, median latency was 42% lower with autoscaling (538 ms to 313 ms).
- Under sustained load the cluster autoscaler added a third node after about 196 seconds. Each service reached 4 pods; the autoscalers asked for 6, but the account's 3-node limit capped them.
- At 100 users both runs hit the same ceiling, so the limit there is not pod count. It is most likely node CPU and the single Postgres instance per domain, though I did not isolate which.

![Ready pods per service and node count during sustained load](report-images/autoscaling.png)

Raw CSVs, including the pod and node timeline, are in `docs/perf/`.

## Post-mortem

**What went well**
- The outbox with Kafka made the pipeline reliable and replayable.
- One shared observability package gave every service metrics and tracing.
- A database per domain kept service boundaries clear.
- MCP let the agent gain new tools without new code.

**What was hard**
- OAuth for three providers, each with its own redirect URIs, scopes and tenant settings.
- Provider webhooks need a public URL, so live sync could not be tested locally.
- LLM output has to be treated as untrusted input: wrong types, placeholders, replies addressed to the user.
- A React effect silently wiped generated drafts.

**What I would do differently**
- Deploy to the cluster early, since webhooks and OAuth only work there.
- Load test from the start. Tracing showed a per-request HTTP client in the gateway was costing a lot of CPU.
- Validate every LLM response against a schema.
- Start with fewer services, then split them.

**Limitations**
- Microsoft (Outlook and Teams) is implemented but not verified end to end, because the Microsoft OAuth app was not working during development due to having a student account.
- Autoscaling is capped by the 3-node droplet limit.
- `mail.message.updated`, `mail.message.deleted` and `teams.draft.send` have no consumers yet but were created for future work.

## Feedback on the assignment

**What I liked**
- Open ended project where we could make essentially any app that we thought was cool
- No required tech stack where we were free to choose which tools to use, both for development and microservice tools.
- Reward for making a more complex project in the form of extra credit.

**Suggestions**
- Having a midpoint check in for app deployment.
- Getting credits provided for deployment as pricing can get high for large applications.
