---
title: "Sources"
source: https://docs.goauthentik.io/users-sources/sources/
created: 2025-12-04
---
On this page

Sources allow you to connect authentik to an external user directory. Sources can also be used with social login providers such as Facebook, Twitter, or GitHub.

### Find your source[​](#find-your-source "Direct link to Find your source")

Sources are in the following general categories:

* **Protocols** ([Kerberos](/users-sources/sources/protocols/kerberos/), [LDAP](/users-sources/sources/protocols/ldap/), [OAuth](/users-sources/sources/protocols/oauth/), [SAML](/users-sources/sources/protocols/saml/), and [SCIM](/users-sources/sources/protocols/scim/))
* [**Property mappings**](/users-sources/sources/property-mappings/) or how to import data from a source
* **Directory synchronization** (Active Directory, FreeIPA)
* **Social logins** (Apple, Discord, Twitch, Twitter, and many others)

For instructions to add a specific source, refer to the documentation links in the left navigation pane.

### Add sources to default login page[​](#add-sources-to-default-login-page "Direct link to Add sources to default login page")

To have sources show on the default login screen you will need to add them to the flow. The process below assumes that you have not created or renamed the default stages and flows.

1. Log in to authentik as an administrator and open the authentik Admin interface.
2. Navigate to **Flows and Stages** > **Flows**.
3. Click the **default-authentication-flow**.
4. Click the **Stage Bindings** tab.
5. Click **Edit Stage** on the **default-authentication-identification** stage.
6. Under **Source settings**, add sources to **Selected sources** to have them displayed on the authentik login page.

* [Find your source](#find-your-source)* [Add sources to default login page](#add-sources-to-default-login-page)