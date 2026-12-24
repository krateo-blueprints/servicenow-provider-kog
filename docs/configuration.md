---
type: Configuration
title: servicenow-provider-kog — configuration
description: The chart's only value and the two ways to sign in.
resource: oci://ghcr.io/krateo-blueprints/charts/servicenow-provider-kog
tags: [krateo, kog, servicenow]
timestamp: 2026-12-24T00:00:00Z
---

# Configuration

| Value | Meaning |
| --- | --- |
| `servicenow.baseUrl` | Address of the instance, without a path or a slash at the end. Required. |

A `ChangeRequestConfiguration` names the Secret with the login: `authentication.basic` (`usernameRef`, `passwordRef`) or `authentication.bearer` (`tokenRef`, an OAuth
access token). The operator doesn't renew a token.
