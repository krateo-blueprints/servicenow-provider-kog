---
type: Usage
title: servicenow-provider-kog — usage
description: Install the operator, sign in and create a change request.
resource: oci://ghcr.io/krateo-blueprints/charts/servicenow-provider-kog
tags: [krateo, kog, servicenow]
timestamp: 2026-12-24T00:00:00Z
---

# Usage

1. Install oasgen-provider 1.21.0 or newer, but not 1.23.0; 1.24.0 is recommended.
2. Install the chart from a checkout (there is no release yet). Replace `CHART_VERSION` in `chart/Chart.yaml` with `0.0.0` first:

   ```sh
   helm install servicenow-provider-kog ./chart -n krateo-system --set servicenow.baseUrl=https://example.service-now.com
   ```

3. Store the login in a Secret and apply the [example](../examples/change-request/README.md).

**Check the read right first.** Sign in as the operator's user and open an existing change request. Without that right the operator can create one record too many,
because ServiceNow doesn't say that something is hidden.
