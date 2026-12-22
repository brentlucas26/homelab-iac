# ADR-007 — Manage WAN protection through the assignment API

## Status

Accepted. Extends [ADR-004](004-opnsense-automation.md).

## Decision

Read `interfaces/assignment/get_item/wan` and compare `blockpriv` and
`blockbogons` with inventory. When either differs, post only these fields
to `interfaces/assignment/set_item/wan`, require a saved response and
notify the assignment reconfigure handler. Verify both flags and check
for pending changes. The public modem connection requires both flags on.

## Consequences

A direct XML edit would replace the entire configuration for two settings
and could overwrite a concurrent change. The API keeps validation on the
firewall and limits the write to the intended fields. The SSH XML workflow
remains restricted to assigned OPT interfaces for static IPv4.

If the assignment schema changes, fail the play and inspect the API from
HOME or the rescue port. Do not fall back to replacing WAN XML. For a
Spectrum rollback follow the [ordered steps](../runbooks/LEGACY.md).
