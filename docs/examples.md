---
type: Guide
title: servicenow-provider-kog — examples
description: A complete change request with its sign-in.
resource: oci://ghcr.io/krateo-blueprints/charts/servicenow-provider-kog
tags: [krateo, kog, servicenow]
timestamp: 2026-12-24T00:00:00Z
---

# Example

```yaml
apiVersion: servicenow.ogen.krateo.io/v1alpha1
kind: ChangeRequestConfiguration
metadata: {name: servicenow, namespace: team-a}
spec:
  authentication:
    basic:
      usernameRef: {name: servicenow-login, namespace: team-a, key: username}
      passwordRef: {name: servicenow-login, namespace: team-a, key: password}
---
apiVersion: servicenow.ogen.krateo.io/latest
kind: ChangeRequest
metadata: {name: new-database, namespace: team-a}
spec:
  configurationRef: {name: servicenow, namespace: team-a}
  correlation_id: team-a/new-database
  short_description: New database for the shop
  start_date: "2027-01-31 09:00:00"
  end_date: "2027-01-31 11:00:00"
```
