---
title: "Kubernetes installation"
source: https://docs.goauthentik.io/install-config/install/kubernetes/
created: 2025-12-04
---
On this page

You can install authentik to run on Kubernetes using a Helm Chart.

info

You can also [view a video walk-through](https://www.youtube.com/watch?v=O1qUbrk4Yc8) of the installation process on Kubernetes (with bonus details about email configuration and other important options).

## Requirements[​](#requirements "Direct link to Requirements")

* Kubernetes
* Helm

## Video[​](#video "Direct link to Video")

## Generate Passwords[​](#generate-passwords "Direct link to Generate Passwords")

Start by generating passwords for the database and cache. You can use either of the following commands:

```
pwgen -s 50 1  
openssl rand 60 | base64 -w 0
```

## Set Values[​](#set-values "Direct link to Set Values")

Create a `values.yaml` file with a minimum of these settings:

```
authentik:  
    secret_key: "PleaseGenerateASecureKey"  
    # This sends anonymous usage-data, stack traces on errors and  
    # performance data to sentry.io, and is fully opt-in  
    error_reporting:  
        enabled: true  
    postgresql:  
        password: "ThisIsNotASecurePassword"  
  
server:  
    ingress:  
        # Specify kubernetes ingress controller class name  
        ingressClassName: nginx | traefik | kong  
        enabled: true  
        hosts:  
            - authentik.domain.tld  
  
postgresql:  
    enabled: true  
    auth:  
        password: "ThisIsNotASecurePassword"
```

See all configurable values on [ArtifactHub](https://artifacthub.io/packages/helm/goauthentik/authentik).

## Install authentik Helm Chart[​](#install-authentik-helm-chart "Direct link to Install authentik Helm Chart")

Now, execute the following commands to install authentik:

```
helm repo add authentik https://charts.goauthentik.io  
helm repo update  
helm upgrade --install authentik authentik/authentik -f values.yaml
```

During the installation process, the database migrations will be applied automatically on startup.

## Accessing authentik[​](#accessing-authentik "Direct link to Accessing authentik")

After the installation is complete, access authentik at `https://<ingress-host-name>/if/flow/initial-setup/`. Here, you can set a password for the default `akadmin` user.

info

You will get a `Not Found` error if initial setup URL doesn't include the trailing forward slash `/`. Make sure you use the complete url (`http://<ingress-host-name>/if/flow/initial-setup/`) including the trailing forward slash.

## PostgreSQL production setup[​](#postgresql-production-setup "Direct link to PostgreSQL production setup")

We recommend using another installation method for PostgreSQL than the one provided that is only intended for demonstration and testing purposes. We recommend the following operators:

* [CloudNativePG](https://github.com/cloudnative-pg/cloudnative-pg)
* [Zalando Postgres Operator](https://github.com/zalando/postgres-operator)

## Email configuration (optional but recommended)[​](#email-configuration-optional-but-recommended "Direct link to Email configuration (optional but recommended)")

It is also recommended to configure global email settings. These are used by authentik to notify administrators about alerts, configuration issues and new releases. They can also be used by [Email stages](/add-secure-apps/flows-stages/stages/email/) to send verification/recovery emails.

For more information, refer to our [Email configuration](/install-config/email/) documentation.

* [Requirements](#requirements)* [Video](#video)* [Generate Passwords](#generate-passwords)* [Set Values](#set-values)* [Install authentik Helm Chart](#install-authentik-helm-chart)* [Accessing authentik](#accessing-authentik)* [PostgreSQL production setup](#postgresql-production-setup)* [Email configuration (optional but recommended)](#email-configuration-optional-but-recommended)