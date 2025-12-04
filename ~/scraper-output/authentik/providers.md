---
title: "Providers"
source: https://docs.goauthentik.io/providers/
created: 2025-12-04
---
A Provider is an authentication method, a service that is used by authentik to authenticate the user for the associated application. Common Providers are OpenID Connect (OIDC)/OAuth2, LDAP, SAML, a generic proxy provider, and others.

Providers are the "other half" of [applications](/add-secure-apps/applications/). They typically exist in a 1-to-1 relationship; each application needs a provider and every provider can be used with one application.

You can create a new provider in the Admin interface, or you can use the [**Create with Provider** option](/add-secure-apps/applications/manage_apps/#create-an-application-and-provider-pair) to create a new application and its provider at the same time.

Applications can use additional providers to augment the functionality of the main provider. For more information, see [Backchannel providers](/add-secure-apps/applications/manage_apps/#backchannel-providers).

When you create certain types of providers, you need to select specific [flows](/add-secure-apps/flows-stages/flow/) to apply to users who access authentik via the provider. To learn more, refer to our [default flow documentation](/add-secure-apps/flows-stages/flow/examples/default_flows/).

You can also create a SAML provider by uploading an SP metadata XML file that contains the service provider's configuration data. SAML metadata is used to share configuration information between the Identity Provider (IdP) and the Service Provider (SP). An SP metadata XML file typically contains the SP certificate, the entity ID, the Assertion Consumer Service URL (ACS URL), and a log out URL (SingleLogoutService).

To learn more about each provider type, refer to the documentation for each provider:

[## 🗃️ Property Mappings

1 item](/add-secure-apps/providers/property-mappings/)

[## 📄️ Single Logout

Single Logout (SLO) is a security feature that logs users out of all active applications when they log out of authentik. It uses the OAuth2/OpenID Connect front-channel and back-channel logout specifications in combination with SAML's Single Logout specification.](/add-secure-apps/providers/single-logout/)

[## 🗃️ Google Workspace Provider

2 items](/add-secure-apps/providers/gws/)

[## 🗃️ LDAP Provider

1 item](/add-secure-apps/providers/ldap/)

[## 🗃️ Microsoft Entra ID Provider

2 items](/add-secure-apps/providers/entra/)

[## 🗃️ OAuth2 Provider

6 items](/add-secure-apps/providers/oauth2/)

[## 🗃️ Proxy Provider

3 items](/add-secure-apps/providers/proxy/)

[## 🗃️ RAC (Remote Access Control) Provider

3 items](/add-secure-apps/providers/rac/)

[## 📄️ RADIUS Provider

You can configure a Radius provider for applications that don't support any other protocols or that require Radius.](/add-secure-apps/providers/radius/)

[## 🗃️ SAML Provider

2 items](/add-secure-apps/providers/saml/)

[## 📄️ SCIM Provider

SCIM (System for Cross-domain Identity Management) is a set of APIs to provision users and groups. The SCIM provider in authentik supports SCIM 2.0 and can be used to provision and sync users from authentik into other applications.](/add-secure-apps/providers/scim/)

[## 🗃️ SSF Provider

1 item](/add-secure-apps/providers/ssf/)