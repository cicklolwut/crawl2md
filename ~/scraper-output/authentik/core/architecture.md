---
title: "Architecture"
source: https://docs.goauthentik.io/core/architecture/
created: 2025-12-04
---
On this page

authentik consists of a handful of components, most of which are required for a functioning setup.

### Server[​](#server "Direct link to Server")

The server container consists of two sub-components, the actual server itself and the embedded outpost. Incoming requests to the server container(s) are routed by a lightweight router to either the *Core* server or the embedded outpost. This router also handles requests for any static assets such as JavaScript and CSS files.

#### Core[​](#core "Direct link to Core")

The core sub-component handles most of authentik's logic, such as API requests, flow executions, any kind of SSO requests, etc.

#### Embedded outpost[​](#embedded-outpost "Direct link to Embedded outpost")

Similar to [other outposts](/add-secure-apps/outposts/), this outpost allows using [Proxy providers](/add-secure-apps/providers/proxy/) without deploying a separate outpost.

#### Persistence[​](#persistence "Direct link to Persistence")

* `/media` is used to store icons and such, but not required, and if not mounted, authentik will allow you to set a URL to icons in place of a file upload

### Worker[​](#worker "Direct link to Worker")

This container executes background tasks, such as sending emails, the event notification system, and everything you can see on the *System Tasks* page in the Admin interface.

#### Persistence[​](#persistence-1 "Direct link to Persistence")

* `/certs` is used for authentik to import external certs, which in most cases shouldn't be used for SAML, but rather if you use authentik without a reverse proxy, this can be used for example for the [Let's Encrypt integration](/sys-mgmt/certificates/#lets-encrypt-integration)
* `/templates` is used for [custom email templates](/add-secure-apps/flows-stages/stages/email/#custom-templates), and as with the other ones fully optional

### PostgreSQL[​](#postgresql "Direct link to PostgreSQL")

authentik uses PostgreSQL to store all of its configuration and other data (excluding uploaded files).

#### Persistence[​](#persistence-2 "Direct link to Persistence")

* `/var/lib/postgresql/data` is used to store the PostgreSQL database

On Kubernetes, with the default Helm chart and using the packaged PostgreSQL sub-chart, persistent data is stored in a PVC.

* [Server](#server)* [Worker](#worker)* [PostgreSQL](#postgresql)