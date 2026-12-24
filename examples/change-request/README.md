---
type: Example
title: servicenow-provider-kog — change request example
description: A complete change request with its sign-in.
resource: oci://ghcr.io/krateo-blueprints/charts/servicenow-provider-kog
tags: [krateo, kog, servicenow]
timestamp: 2026-12-24T00:00:00Z
---

# A change request with its sign-in

1. Create the Secret `servicenow-login` in the namespace `team-a` with the keys `username` and `password`.
2. Set your own `correlation_id`, then apply the file:

   ```sh
   kubectl apply -f examples/change-request/change-request.yaml
   kubectl -n team-a get changerequests.servicenow.ogen.krateo.io new-database -o yaml
   ```

The status shows the number, state, approval and link.
