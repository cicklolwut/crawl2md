---
title: "Automated install"
source: https://docs.goauthentik.io/install-config/automated-install/
created: 2025-12-04
---
On this page

To install authentik automatically (skipping the Out-of-box experience), you can use the following environment variables on the worker container:

### `AUTHENTIK_BOOTSTRAP_PASSWORD`[​](#authentik_bootstrap_password "Direct link to authentik_bootstrap_password")

Configure the default password for the `akadmin` user. Only read on the first startup. Can be used for any flow executor.

### `AUTHENTIK_BOOTSTRAP_TOKEN`[​](#authentik_bootstrap_token "Direct link to authentik_bootstrap_token")

Create a token for the default `akadmin` user. Only read on the first startup. The string you specify for this variable is the token key you can use to authenticate yourself to the API.

### `AUTHENTIK_BOOTSTRAP_EMAIL`[​](#authentik_bootstrap_email "Direct link to authentik_bootstrap_email")

Set the email address for the default `akadmin` user.

## Kubernetes[​](#kubernetes "Direct link to Kubernetes")

In the Helm values, set the `akadmin` user password and token:

```
authentik:  
    bootstrap_token: test  
    bootstrap_password: test
```

To store the password and token in a secret, use:

```
global:  
    envFrom:  
        - secretRef:  
              name: _some-secret_
```

where *some-secret* contains the environment variables as in the documentation above.

* [`AUTHENTIK_BOOTSTRAP_PASSWORD`](#authentik_bootstrap_password)* [`AUTHENTIK_BOOTSTRAP_TOKEN`](#authentik_bootstrap_token)* [`AUTHENTIK_BOOTSTRAP_EMAIL`](#authentik_bootstrap_email)* [Kubernetes](#kubernetes)