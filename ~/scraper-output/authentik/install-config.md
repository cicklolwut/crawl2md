---
title: "Installation and Configuration"
source: https://docs.goauthentik.io/install-config/
created: 2025-12-04
---
Everything you need to get authentik up and running!

The installation process for our free open source version and our [Enterprise](/enterprise/) version are exactly the same. For information about obtaining an Enterprise license, refer to [License management](/enterprise/manage-enterprise/#license-management) documentation.

For information about upgrading to a new version, refer to the **Upgrade** section in the relevant [Release Notes](/releases/) and to our [Upgrade authentik](/install-config/upgrade/) documentation.

[## 🗃️ Installation

3 items](/install-config/install/docker-compose/)

[## 📄️ Configuration

This page details all the authentik configuration options that you can set via environment variables.](/install-config/configuration/)

[## 📄️ Email

This page covers both configuring authentik to send emails and testing that email delivery is working.](/install-config/email/)

[## 📄️ Upgrade authentik

Upgrading to the latest version of authentik, whether a new major release or a patch, involves running a few commands to pull down the latest images and then restarting the servers and databases.](/install-config/upgrade/)

[## 📄️ Beta and release candidate versions

You can test upcoming authentik versions before they are released as stable. There are two types of pre-release versions available:](/install-config/beta/)

[## 📄️ Reverse-proxy

Since authentik uses WebSockets to communicate with Outposts, it does not support HTTP/1.0 reverse-proxies. The HTTP/1.0 specification does not officially support WebSockets or protocol upgrades, though some clients may allow it.](/install-config/reverse-proxy/)

[## 📄️ Automated install

To install authentik automatically (skipping the Out-of-box experience), you can use the following environment variables on the worker container:](/install-config/automated-install/)

[## 📄️ High availability

High availability refers to system design that minimizes downtime even in the event of failures or disruptions.](/install-config/high-availability/)

[## 📄️ Air-gapped environments

Outbound connections](/install-config/air-gapped/)