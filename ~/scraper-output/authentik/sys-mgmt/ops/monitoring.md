---
title: "Monitoring"
source: https://docs.goauthentik.io/sys-mgmt/ops/monitoring/
created: 2025-12-04
---
On this page

authentik can be easily monitored in multiple ways.

## Server monitoring[​](#server-monitoring "Direct link to Server monitoring")

Configure your monitoring software to send requests to `/-/health/live/`, which will return a `HTTP 200` response as long as authentik is running. You can also send HTTP requests to `/-/health/ready/`, which will return `HTTP 200` if a PostgreSQL connection can be established correctly.

## Worker monitoring[​](#worker-monitoring "Direct link to Worker monitoring")

The worker container can be monitored by running `ak healthcheck` in the worker container. This will check that the worker is running and ensure that a PostgreSQL connection can be established correctly.

You can also send HTTP requests to `/-/health/ready/`, which will return `HTTP 200` if a PostgreSQL connection can be established correctly.

## Outpost monitoring[​](#outpost-monitoring "Direct link to Outpost monitoring")

Both kinds of outpost (proxy and LDAP) listen on a separate port (9300) and can be monitored by sending HTTP requests to `/outpost.goauthentik.io/ping`.

---

Both Docker Compose and Kubernetes deployments use these methods by default to determine when authentik is ready after starting, and to only route traffic to healthy instances; unhealthy instances are restarted.

## Metrics[​](#metrics "Direct link to Metrics")

Both the core authentik server, worker and any outposts expose Prometheus metrics on a separate port (9300), which can be scraped to gather further insight into authentik's state. The metrics require no authentication, as they are hosted on a separate, non-exposed port by default.

You can find an example dashboard here: [grafana.com](https://grafana.com/grafana/dashboards/14837-authentik/)

![](/assets/images/dashboard-f5e7a20842164655ddc848ee4ac5fac6.png)

* [Server monitoring](#server-monitoring)* [Worker monitoring](#worker-monitoring)* [Outpost monitoring](#outpost-monitoring)* [Metrics](#metrics)