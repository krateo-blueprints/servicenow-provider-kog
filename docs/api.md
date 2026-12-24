---
type: Reference
title: servicenow-provider-kog — api
description: The fields of ChangeRequest.
resource: oci://ghcr.io/krateo-blueprints/charts/servicenow-provider-kog
tags: [krateo, kog, servicenow]
timestamp: 2026-12-24T00:00:00Z
---

# API

`ChangeRequest`, group `servicenow.ogen.krateo.io`, version `latest`.

| Field | Meaning |
| --- | --- |
| `correlation_id` | Your own unique reference. Required, can't be changed. |
| `short_description` | Title. Required. |
| `type` | Kind of change, used only when the record is created |
| `description`, `justification`, `implementation_plan`, `backout_plan`, `test_plan` | Texts |
| `assignment_group` | sys_id of the group, not its name |
| `start_date`, `end_date` | Planned times in UTC, for example `2027-01-31 09:00:00` |

Status: `number`, `state`, `approval`, `link`, `sys_id`, `correlation_id`. ServiceNow's own codes are shown, because each instance can change their meaning.
