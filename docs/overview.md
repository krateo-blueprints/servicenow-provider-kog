---
type: Architecture
title: servicenow-provider-kog — overview
description: How the operator finds, creates and updates a change request, and what it refuses to do.
resource: oci://ghcr.io/krateo-blueprints/charts/servicenow-provider-kog
tags: [krateo, kog, servicenow]
timestamp: 2026-12-24T00:00:00Z
---

# Overview

The chart installs an OpenAPI document and a RestDefinition. oasgen-provider generates the `ChangeRequest` kind from them and runs the operator, which calls
ServiceNow's Table API directly.

| Situation | What the operator does |
| --- | --- |
| No record with this `correlation_id` | creates one |
| One record | takes it over and changes it to match the resource |
| Two or more | stops and changes none |
| State or approval changes in ServiceNow | shows it, writes nothing |
| The record can't be read (404) | stops with an error; it doesn't create another one |
| The search is ignored and returns other records | stops with an error |
| The resource is deleted | keeps the record in ServiceNow |

## Where the OpenAPI document comes from
ServiceNow offers no public download that we found; an instance exports the document from its REST API Explorer. Paths and parameters follow such exports. They describe
no record fields, only status 200 and no sign-in, so those parts are written by hand from the documentation.
