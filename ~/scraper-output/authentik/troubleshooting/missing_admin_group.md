---
title: "Missing admin group"
source: https://docs.goauthentik.io/troubleshooting/missing_admin_group/
created: 2025-12-04
---
If all of the Admin groups have been deleted, or misconfigured during sync, you can use the following command to gain access back.

Run the following command, where *username* is the user you want to add to the newly created group:

```
docker compose run --rm server ak create_admin_group username
```

or, for Kubernetes, run

```
kubectl exec -it deployment/authentik-worker -c worker -- ak create_admin_group username
```