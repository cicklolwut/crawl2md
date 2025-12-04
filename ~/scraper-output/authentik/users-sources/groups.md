---
title: "About groups"
source: https://docs.goauthentik.io/users-sources/groups/
created: 2025-12-04
---
On this page

For information about creating and editing groups refer to [Manage groups](/users-sources/groups/manage_groups/).

## Hierarchy[​](#hierarchy "Direct link to Hierarchy")

Groups can be children of another group. Members of children groups are effective members of the parent group.

When you bind a group to an application or flow, any members of any child group of the selected group will have access.

Recursion is limited to 20 levels to prevent deadlocks.

## Attributes[​](#attributes "Direct link to Attributes")

Attributes of groups are recursively merged, for all groups the user is a member of. For more information, see [Group properties and attributes](/users-sources/groups/group_ref/).

* [Hierarchy](#hierarchy)* [Attributes](#attributes)