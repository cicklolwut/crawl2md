---
title: "Customize a flow"
source: https://docs.goauthentik.io/customize/interfaces/flow/
created: 2025-12-04
---
On this page

Typically, settings for flows are defined as defaults in the [Brand settings](/brands/). However, it’s important to note that some flows are executed before the specific user is authenticated and thus before authentik can determine which user is viewing the flow (for example, the `default-authentication-flow`!). Consequently, using default settings for all flows ensures a more consistent user experience.

Two settings that you can configure per flow are the *background image* for the flow, and the *layout*.

## Customize a flow's background image[​](#customize-a-flows-background-image "Direct link to Customize a flow's background image")

You can define a:

* Default background image for all flows, set in the instance's [brand](/brands/)
* A background image for [one or more specific flows](/add-secure-apps/flows-stages/flow/#flow-configuration-options) (overrides the default)

## Set the layout for a flow[​](#set-the-layout-for-a-flow "Direct link to Set the layout for a flow")

To define the layout for a flow, edit the flow and under **Appearance settings > Layout** select how the UI displays the flow when it is executed; with stacked elements, content left or right, and sidebar left or right.

* [Customize a flow's background image](#customize-a-flows-background-image)* [Set the layout for a flow](#set-the-layout-for-a-flow)