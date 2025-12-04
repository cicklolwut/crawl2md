---
title: "Upgrading an Outpost"
source: https://docs.goauthentik.io/add-secure-apps/outposts/upgrading/
created: 2025-12-04
---
Outposts deployed using the [Docker](/add-secure-apps/outposts/integrations/docker/) or [Kubernetes](/add-secure-apps/outposts/integrations/kubernetes/) integrations are managed by authentik and are upgraded automatically. Outposts deployed manually via [Docker](/add-secure-apps/outposts/manual-deploy-docker-compose/) or [Kubernetes](/add-secure-apps/outposts/manual-deploy-kubernetes/) must be upgraded by updating the outpost's image tag to the new version.

To check if any outposts are out-of-date, navigate to **Applications** > **Outposts** and look for a message in the **Health and Version** column.

A red warning message will be shown on any outposts running outdated versions:

![](/assets/images/outpost-upgrade-298a75702226b4828804b5232b3fcc3a.png)

An up-to-date outpost will show a green message indicating the last successful connection with authentik:

![](/assets/images/outpost-upgrade2-e97e99812e17d401a19f2a292942bb2d.png)