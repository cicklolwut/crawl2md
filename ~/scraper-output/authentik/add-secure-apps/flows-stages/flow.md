---
title: "Flows"
source: https://docs.goauthentik.io/add-secure-apps/flows-stages/flow/
created: 2025-12-04
---
On this page

Flows are a major component in authentik. In conjunction with stages and [policies](/customize/policies/), flows are at the heart of our system of building blocks, used to define and execute the workflows of authentication, authorization, enrollment, and user settings.

There are over a dozen default, out-of-the box flows available in authentik. Users can decide if they already have everything they need with the [default flows](/add-secure-apps/flows-stages/flow/examples/default_flows/) or if they want to [create](#create-a-custom-flow) their own custom flow, using the Admin interface, Terraform, or via the API.

A flow is a method of describing a sequence of stages. A stage represents a single verification or logic step. By connecting a series of stages within a flow (and optionally attaching policies as needed) you can build a highly flexible process for authenticating users, enrolling them, and more.

For example a standard login flow would consist of the following stages:

* **Identification stage**: user identifies themselves via a username or email address
* **Password stage**: the user's password is checked against the hash in the database
* **Login stage**: this stage attaches a currently pending user to the current session

When these stages are successfully completed, authentik logs in the user.

![](/assets/images/simple_stages-4992cc293c88fe0a001304826e35d7c1.png)

By default, policies are evaluated dynamically, right before the stage (to which a policy is bound) is presented to the user. This flexibility allows the login process to continue, change, or stop, based on the success or failure of each policy.

This default behaviour can be altered by enabling the **Evaluate when flow is planned** option on the stage binding. With this setting a *flow plan* containing all stages is generated upon flow execution. This means that all attached policies are evaluated upon execution. For more information about flow plans, read our [flow context documentation](/add-secure-apps/flows-stages/flow/context/).

## Policies and permissions[​](#policies-and-permissions "Direct link to Policies and permissions")

Flows can have [policies](/add-secure-apps/flows-stages/stages/) assigned to them. These policies determine if the current user is allowed to see and use this flow.

Keep in mind that in certain circumstances, policies cannot match against users and groups as there is no authenticated user yet.

## Import or export a flow[​](#import-or-export-a-flow "Direct link to Import or export a flow")

Flows can be imported and exported (as [blueprints](/customize/blueprints/working_with_blueprints/)) to share with other people, the community, and for troubleshooting.

Flows can be imported to add new functionality to existing flows, or to add a new custom flow.

You can download our [Example flows](/add-secure-apps/flows-stages/flow/examples/flows/) and then import them into your authentik instance, or create a new flow.

Starting with authentik 2022.8, flows are exported as YAML, but legacy JSON-based flows can still be imported.

## Create a custom flow[​](#create-a-custom-flow "Direct link to Create a custom flow")

To create a flow, follow these steps:

1. Log in to authentik as an administrator and open the Admin interface.
2. In the Admin interface, navigate to **Flows and Stages > Flows**.
3. Click **Create**, define the flow using the [configuration settings](#flow-configuration-options) described below, and then click **Finish**.

After creating the flow, you can then [bind specific stages](/add-secure-apps/flows-stages/stages/#bind-a-stage-to-a-flow) to the flow and [bind policies](/customize/policies/working_with_policies/) to the flow to further customize the user's log in and authentication process.

To determine which flow should be used, authentik will first check which default authentication flow is configured in the active [**Brand**](/brands/). If no default is configured there, the policies in all flows with the matching designation are checked, and the first flow with matching policies sorted by `slug` will be used.

## Flow configuration options[​](#flow-configuration-options "Direct link to Flow configuration options")

When creating or editing a flow in the UI of the Admin interface, you can set the following configuration options.

![](/assets/images/create-flow-46ef4ed854ea468b8d5845ce57f6cbdf.png)

**Name**: Enter a descriptive name. This is the name that will appear on the list of flows in the Admin interface.

**Title**: This is the title that will appear on the flow as the end-user logs in and encounters the flow.

**Slug**: The slug will be used, and appear, in the URL when the flow is in use.

**Designation**: Flows are designated for a single purpose. This designation changes when a flow is used. The following designations are available:

* **Authentication**: this option designates a flow to be used for authentication. The authentication flow should always contain a [**User Login**](/add-secure-apps/flows-stages/stages/user_login/) stage, which attaches the staged user to the current session.
* **Authorization**: designates a flow to be used for authorization of an application. Can be used to add additional verification steps before the user is allowed to access an application. This flow is defined per provider, when the provider is created, to state whether implicit or explicit authorization is required.
* **Enrollment**: designates a flow for enrollment. This flow can contain any amount of verification stages, such as [**Email**](/add-secure-apps/flows-stages/stages/email/) or **Captcha**. At the end, to create the user, you can use the [**User Write**](/add-secure-apps/flows-stages/stages/user_write/) stage, which either updates the currently staged user, or if none exists, creates a new one.
* **Invalidation**: designates a default flow to be used to invalidate a session. Use `default-invalidation-flow` for invalidation from authentik itself, or use `default-provider-invalidation-flow` to invalidate when the session of an application ends. When you use the `default-invalidation-flow` as a global invalidation flow, it should contain a [**User Logout**](/add-secure-apps/flows-stages/stages/user_logout/) stage. When you use the `default-provider-invalidation-flow` (supported with OIDC, SAML, Proxy, and RAC providers), you can configure this default flow to present users log-off options such as "log out of the app but remain logged in to authentik" or "return to the **My Applications** page", or "log out completely". (Alternatively, you can create a custom invalidation flow, with a branded background image.)
* **Recovery**: designates a flow for recovery. This flow normally contains an [**Identification**](/add-secure-apps/flows-stages/stages/identification/) stage to find the user. It can also contain any amount of verification stages, such as [**Email**](/add-secure-apps/flows-stages/stages/email/) or [**CAPTCHA**](/add-secure-apps/flows-stages/stages/captcha/). Afterwards, use the [**Prompt**](/add-secure-apps/flows-stages/stages/prompt/) stage to ask the user for a new password and the [**User Write**](/add-secure-apps/flows-stages/stages/user_write/) stage to update the password.
* **Stage configuration**: designates a flow for general setup. This designation doesn't have any constraints in what you can do. For example, by default this designation is used to configure authenticators, like change a password and set up TOTP.
* **Unenrollment**: designates a flow for unenrollment. This flow can contain any amount of verification stages, such as [**email**](/add-secure-apps/flows-stages/stages/email/) or [**Captcha**](/add-secure-apps/flows-stages/stages/captcha/). As a final stage, to delete the account, use the [**user\_delete**](/add-secure-apps/flows-stages/stages/user_delete/) stage.

**Authentication**: Using this option, you can configure whether the the flow requires initial authentication or not, whether the user must be a superuser, if the flow can only be started after being redirected by a [Redirect stage](/add-secure-apps/flows-stages/stages/redirect/), or if the flow requires an outpost.

**Behavior settings**:

* **Compatibility mode**: Toggle this option on to increase compatibility with password managers and mobile devices. Password managers like [1Password](https://1password.com/), for example, don't need this setting to be enabled, when accessing the flow from a desktop browser. However accessing the flow from a mobile device might necessitate this setting to be enabled.

  The technical reasons for this settings' existence is due to the JavaScript libraries we're using for the default flow interface. These interfaces are implemented using [Lit](https://lit.dev/), which is a modern web development library. It uses a web standard called ["Shadow DOMs"](https://developer.mozilla.org/en-US/docs/Web/API/Web_components/Using_shadow_DOM), which makes encapsulating styles simpler. Due to differences in Browser APIs, many password managers are not compatible with this technology.

  When the compatibility mode is enabled, authentik uses a polyfill which emulates the Shadow DOM APIs without actually using the feature, and instead a traditional DOM is rendered. This increases support for password managers, especially on mobile devices.
* **Denied action**: Configure what happens when access to a flow is denied by a policy. By default, authentik will redirect to a `?next` parameter if set, and otherwise show an error message.

  + `MESSAGE_CONTINUE`: Show a message if no `?next` parameter is set, otherwise redirect.
  + `MESSAGE`: Always show error message.
  + `CONTINUE`: Always redirect, either to `?next` if set, otherwise to the default interface.
* **Policy engine mode**: Configure the flow to succeed in *any* policy passes, or only if *all* policies pass.

**Appearance Settings**:

* **Layout**: select how the UI displays the flow when it is executed; with stacked elements, content left or right, and sidebar left or right.
* **Background**: optionally, select a background image for the UI presentation of the flow. This overrides any default background image configured in the [Branding settings](/brands/#branding-settings).

## Edit or delete a flow[​](#edit-or-delete-a-flow "Direct link to Edit or delete a flow")

* To edit a flow, navigate to **Flows and Stages > Flows** in the Admin interface, and then click **Edit** for the flow that you want to modify.
* To delete a flow, navigate to **Flows and Stages > Flows** in the Admin interface, select the checkbox in front of the flow that you want to delete, and then click **Delete**. You can retrieve and re-apply that flow by following the steps above to create a new flow.

* [Policies and permissions](#policies-and-permissions)* [Import or export a flow](#import-or-export-a-flow)* [Create a custom flow](#create-a-custom-flow)* [Flow configuration options](#flow-configuration-options)* [Edit or delete a flow](#edit-or-delete-a-flow)