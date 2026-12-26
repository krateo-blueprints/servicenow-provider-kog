# ServiceNow change requests from Kubernetes

## What is this

Installs the operator for `ChangeRequest`: it creates a change request in ServiceNow, keeps its text and planned dates up to date, and shows its number,
state, approval and link.

> **Not proven on a real ServiceNow instance yet.** It passes its tests against a simulation written from ServiceNow's documentation.

### How it behaves
- **It finds its record by `correlation_id`.** Choose a value that is unique in your ServiceNow. An existing record with the same value is taken over and
  changed to match. With two of them the operator stops and changes neither.
- **State and approval are only shown, never changed.** Fields you set in Kubernetes are put back when somebody changes them in ServiceNow.
- **Deleting the resource keeps the record in ServiceNow.** A record deleted in ServiceNow is not created again; the resource shows an error.

### Known limit: a login without the read right
ServiceNow answers a search the same way for "no such record" and "you may not see it". If the login can't read change requests, the operator can't see an existing record with
the same `correlation_id` and creates **one** more. It then stops with an error, because it can't read its own record either.

## Install

What must exist first:

- oasgen-provider 1.21.0 or newer, but not 1.23.0; 1.24.0 is recommended
- A ServiceNow user that may **read**, create and change change requests. Test the read right first (see below).
- A Secret with that user's login, and a `ChangeRequestConfiguration` that names it (basic sign-in or an OAuth access token)

Then follow [usage](docs/usage.md). There is no release yet.

## Configure

The chart has one value, `servicenow.baseUrl`. The sign-in is described in [configuration](docs/configuration.md).

## Examples

[A change request with its sign-in](examples/change-request/README.md)

## Docs

[Index of all documents](docs/index.md)

## Develop & release

`test/e2e/run.sh` runs the nine cases on a fresh Linux machine against a simulated ServiceNow. [What is missing before the first release](docs/release.md)
