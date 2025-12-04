---
title: "Contributing to authentik"
source: https://docs.goauthentik.io/developer-docs/contributing/
created: 2025-12-04
---
On this page

👍🎉 Thanks for taking the time to contribute! 🎉👍

The following is a set of guidelines for contributing to authentik and its components, which are hosted in the [goauthentik Organization](https://github.com/goauthentik) on GitHub. These are mostly guidelines, not rules. Use your best judgment, and feel free to propose changes to this document in a pull request.

We appreciate contributions of code, documentation, enhancements, and bug fixes. Read more [below](#how-can-i-contribute) about the many ways to contribute.

## Code of conduct[​](#code-of-conduct "Direct link to Code of conduct")

We expect all contributors to act professionally and respectfully in all interactions. If there's something you dislike or think can be done better, tell us! We'd love to hear any suggestions for improvement.

## I don't want to read this whole thing I just have a question!!![​](#i-dont-want-to-read-this-whole-thing-i-just-have-a-question "Direct link to I don't want to read this whole thing I just have a question!!!")

Either [create a question on GitHub](https://github.com/goauthentik/authentik/issues/new?assignees=&labels=question&template=question.md&title=) or join [the Discord server](https://goauthentik.io/discord?utm_source=developer-docs).

## What should I know before I get started?[​](#what-should-i-know-before-i-get-started "Direct link to What should I know before I get started?")

### The components[​](#the-components "Direct link to The components")

authentik consists of a few larger components:

* *authentik* — the actual application server, described below.
* *outpost-proxy* — a Go application based on a forked version of oauth2\_proxy, which does identity-aware reverse proxying.
* *outpost-ldap* — a Go LDAP server that uses the *authentik* application server as its backend.
* *outpost-radius* — a Go RADIUS server that uses the *authentik* application server as its backend.
* *web* — the web frontend, both for administrating and using authentik. It is written in TypeScript using lit-html and the PatternFly CSS library.
* *website* — the website/documentation, which uses Docusaurus.

### authentik's structure[​](#authentiks-structure "Direct link to authentik's structure")

authentik is at its very core a Django project. It consists of many individual Django applications. These applications are intended to separate concerns, and they may share code between each other.

These are the current packages:

```
authentik  
├── admin - Administrative tasks and APIs, no models (Version updates, Metrics, system tasks)  
├── api - General API Configuration (Routes, Schema and general API utilities)  
├── blueprints - Handle managed models and their state.  
├── core - Core authentik functionality, central routes, core Models  
├── crypto - Cryptography, currently used to generate and hold Certificates and Private Keys  
├── enterprise - Enterprise features, which are source available but not open source  
├── events - Event Log, middleware and signals to generate signals  
├── flows - Flows, the FlowPlanner and the FlowExecutor, used for all flows for authentication, authorization, etc  
├── lib - Generic library of functions, few dependencies on other packages.  
├── outposts - Configure and deploy outposts on Kubernetes and Docker.  
├── policies - General PolicyEngine  
│   ├── dummy - A Dummy policy used for testing  
│   ├── event_matcher - Match events based on different criteria  
│   ├── expiry - Check when a user's password was last set  
│   ├── expression - Execute any arbitrary python code  
│   ├── password - Check a password against several rules  
│   └── reputation - Check the user's/client's reputation  
├── providers  
│   ├── ldap - Provide LDAP access to authentik users/groups using an outpost  
│   ├── oauth2 - OIDC-compliant OAuth2 provider  
│   ├── proxy - Provides an identity-aware proxy using an outpost  
│   ├── radius - Provides a RADIUS server that authenticates using flows  
│   ├── saml - SAML2 provider  
│   └── scim - SCIM provider  
├── recovery - Generate keys to use in case you lock yourself out  
├── root - Root Django application, contains global settings and routes  
├── sources  
│   ├── kerberos - Sync Kerberos users into authentik  
│   ├── ldap - Sync LDAP users from OpenLDAP or Active Directory into authentik  
│   ├── oauth - OAuth1 and OAuth2 source  
│   ├── plex - Plex source  
│   ├── saml - SAML2 source  
│   └── telegram - Telegram source  
├── stages  
│   ├── authenticator_duo - Configure a DUO authenticator  
│   ├── authenticator_static - Configure TOTP backup keys  
│   ├── authenticator_totp - Configure a TOTP authenticator  
│   ├── authenticator_validate - Validate any authenticator  
│   ├── authenticator_webauthn - Configure a WebAuthn / Passkeys authenticator  
│   ├── captcha - Make the user pass a captcha  
│   ├── consent - Let the user decide if they want to consent to an action  
│   ├── deny - Static deny, can be used with policies  
│   ├── dummy - Dummy stage to test  
│   ├── email - Send the user an email and block execution until they click the link  
│   ├── identification - Identify a user with any combination of fields  
│   ├── invitation - Invitation system to limit flows to certain users  
│   ├── password - Password authentication  
│   ├── prompt - Arbitrary prompts  
│   ├── user_delete - Delete the currently pending user  
│   ├── user_login - Login the currently pending user  
│   ├── user_logout - Logout the currently pending user  
│   └── user_write - Write any currently pending data to the user.  
├── tasks - Background tasks  
└── tenants - Soft tenancy, configure defaults and branding per domain
```

This Django project is running in gunicorn, which spawns multiple workers and threads. Gunicorn is run from a lightweight Go application that reverse-proxies the application and handles static files.

There are also several background tasks that run in Dramatiq, via the `django-dramatiq-postgres` package, with some additional helpers in `authentik.tasks`.

## How can I contribute?[​](#how-can-i-contribute "Direct link to How can I contribute?")

### Reporting bugs[​](#reporting-bugs "Direct link to Reporting bugs")

This section guides you through submitting a bug report for authentik. Following these guidelines helps maintainers and the community understand your report, reproduce the behavior, and find related reports.

Whenever authentik encounters an error, it will be logged as an Event with the type `system_exception`. This event type has a button to directly open a pre-filled GitHub issue form.

This form will have the full stack trace of the error that occurred and shouldn't contain any sensitive data.

### Suggesting enhancements[​](#suggesting-enhancements "Direct link to Suggesting enhancements")

This section guides you through submitting an enhancement suggestion for authentik, including completely new features and minor improvements to existing functionality. Following these guidelines helps maintainers and the community understand your suggestion and find related suggestions.

When you are creating an enhancement suggestion, please fill in [the template](https://github.com/goauthentik/authentik/issues/new?assignees=&labels=enhancement&template=feature_request.md&title=), including the steps that you imagine you would take if the feature you're requesting existed.

### Your first code contribution[​](#your-first-code-contribution "Direct link to Your first code contribution")

#### Local development[​](#local-development "Direct link to Local development")

authentik can be run locally, although depending on which part you want to work on, different prerequisites are required.

This is documented in the [developer docs](/developer-docs/setup/frontend-dev-environment/).

### Help with the docs[​](#help-with-the-docs "Direct link to Help with the docs")

Contributions to the technical documentation are greatly appreciated. Open a PR if you have improvements to make or new content to add. If you have questions or suggestions about the documentation, open an Issue. No contribution is too small.

Please be sure to refer to our [Style Guide](/developer-docs/docs/style-guide/) for the docs, and use a [template](/developer-docs/docs/templates/) to make it easier for you. The style guidelines are also used for any Integrations documentation, and we have a template for Integrations as well, in our [Github repo](https://github.com/goauthentik/authentik) at `/website/integrations/template/service.md`.

### Pull requests[​](#pull-requests "Direct link to Pull requests")

The process described here has several goals:

* Maintain authentik's quality
* Fix problems that are important to users
* Engage the community in working toward the best possible authentik
* Enable a sustainable system for authentik's maintainers to review contributions

Please follow these steps to have your contribution considered by the maintainers:

1. Follow the [style guides](#style-guides)
2. After you submit your pull request, verify that all [status checks](https://help.github.com/articles/about-status-checks/) are passing What if the status checks are failing?If a status check is failing, and you believe that the failure is unrelated to your change, please leave a comment on the pull request explaining why you believe the failure is unrelated. A maintainer will re-run the status check for you. If we conclude that the failure was a false positive, then we will open an issue to track that problem with our status check suite.
3. Ensure your code has tests. While it is not always possible to test every single case, the majority of the code should be tested.

While the prerequisites above must be satisfied prior to having your pull request reviewed, the reviewer(s) may ask you to complete additional design work, tests, or other changes before your pull request can be ultimately accepted.

## Style guides[​](#style-guides "Direct link to Style guides")

### PR naming[​](#pr-naming "Direct link to PR naming")

* Use the format of `<package>: <verb> <description>`
  + See [here](#authentiks-structure) for `package`
  + Examples:
    `providers/saml2: fix parsing of requests`
    `website/docs: add config info for GWS`

### Git commit messages[​](#git-commit-messages "Direct link to Git commit messages")

* Use the format of `<package>: <verb> <description>`
  + See [here](#authentiks-structure) for `package`
  + Example: `providers/saml2: fix parsing of requests`
* Reference issues and pull requests liberally after the first line
* Naming of commits within a PR does not need to adhere to the guidelines as we squash merge PRs

### Python Style Guide[​](#python-style-guide "Direct link to Python Style Guide")

All Python code is linted with [black](https://black.readthedocs.io/en/stable/) and [Ruff](https://docs.astral.sh/ruff).

authentik runs on Python 3.13 at the time of writing this.

* Use native type-annotations wherever possible.
* Add meaningful docstrings when possible.
* Ensure any database migrations work properly from the last stable version (this is checked via CI)
* If your code changes central functions, make sure nothing else is broken.

### Documentation Style Guide[​](#documentation-style-guide "Direct link to Documentation Style Guide")

Refer to the full [Style Guide](/developer-docs/docs/style-guide/) for details, but here are some important highlights:

* Our product name is authentik, with a lower-case "a" and a "k" on the end. Our company name is Authentik Security.
* We use sentence style case in our titles and headings.
* We use **bold** text to name UI components, and *italic* text for variables.
* Use [MDX](https://mdxjs.com/) whenever appropriate. MDX, which uses React components, is useful for creating tabs, action buttons, and advanced content formatting.

* [Code of conduct](#code-of-conduct)* [I don't want to read this whole thing I just have a question!!!](#i-dont-want-to-read-this-whole-thing-i-just-have-a-question)* [What should I know before I get started?](#what-should-i-know-before-i-get-started)
      + [The components](#the-components)+ [authentik's structure](#authentiks-structure)* [How can I contribute?](#how-can-i-contribute)
        + [Reporting bugs](#reporting-bugs)+ [Suggesting enhancements](#suggesting-enhancements)+ [Your first code contribution](#your-first-code-contribution)+ [Help with the docs](#help-with-the-docs)+ [Pull requests](#pull-requests)* [Style guides](#style-guides)
          + [PR naming](#pr-naming)+ [Git commit messages](#git-commit-messages)+ [Python Style Guide](#python-style-guide)+ [Documentation Style Guide](#documentation-style-guide)