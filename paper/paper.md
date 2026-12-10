---
title: 'CSI Driver Observability: a driver-agnostic monitoring stack and reproducible test bed for Kubernetes storage operations'
tags:
  - Kubernetes
  - Container Storage Interface
  - storage systems
  - observability
  - Prometheus
  - reproducibility
authors:
  - name: Chethan Venkatesh
    orcid: 0000-0000-0000-0000
    affiliation: 1
affiliations:
  - name: TODO (author affiliation)
    index: 1
date: 10 December 2026
bibliography: paper.bib
---

<!--
DRAFT. Items the author must complete before submission are marked TODO.
Keep the body between 750 and 1750 words (check with: python paper/wordcount.py).
-->

# Summary

Applications that run on Kubernetes [@Burns2016] obtain persistent storage
through the Container Storage Interface (CSI) [@CSISpec], a standard that lets
any storage system be connected through a vendor-supplied *driver*. Creating,
attaching, resizing and snapshotting a volume each involve a request to the
driver, and these requests can be slow or fail. `CSI Driver Observability`
measures them in the same way for every driver. It consists of a
Prometheus [@Prometheus] and Grafana [@Grafana] deployment for Kubernetes, a
dashboard and a set of recording rules that rely only on the one metric every
standard CSI helper container already reports, optional profiles that add
vendor-specific metrics, and a synthetic metrics generator that reproduces
healthy, degraded and failing storage behaviour on a laptop, without a cluster
or a storage system.

# Statement of need

Studies of container storage, such as comparisons of drivers, measurements of
provisioning latency under load, or evaluations of alerting and anomaly
detection methods, need operation-level latency and error data that is
comparable across storage back ends. In practice this data is fragmented.
Each vendor documents its own metrics and ships its own dashboards, if any, so
results obtained with one driver cannot be set directly against another, and
the monitoring configuration behind a published measurement is rarely
available for reuse.

There is, however, a common denominator. The Kubernetes CSI sidecar containers
(`external-provisioner`, `external-attacher`, `external-resizer` and
`external-snapshotter`) share a metrics library [@CSILibUtils] that records
every call to the driver in a single histogram,
`csi_sidecar_operations_seconds`, labelled with the driver name, the CSI
method and the resulting gRPC status code. `CSI Driver Observability` builds
its dashboard and recording rules on this metric alone. The same queries for
request rate, error rate and latency percentiles, three of the "golden
signals" of service monitoring [@Beyer2016], therefore apply unchanged to any
driver that uses the standard sidecars.

A second obstacle is that a real storage back end is expensive to obtain and
its failures are hard to produce on demand. The project therefore includes a
mock exporter that emits the same metric, with the same labels and histogram
buckets, for three scenarios of increasing severity. Given a random seed it
generates an identical sequence of observations on every run, so a dashboard,
rule or detection threshold can be developed against a known, repeatable
input and the exact input can be shared with others.

The intended users are researchers and students who study the performance and
reliability of container storage, developers of CSI drivers, and storage
administrators.

# State of the field

kube-prometheus and the kubernetes-mixin it bundles [@KubePrometheus] are the
most widely used monitoring configuration for Kubernetes. Their storage
coverage concerns volume capacity and state, and the duration of volume
operations as seen by the kubelet on each node. It does not include the
controller-side CSI calls (provisioning, attaching, resizing, snapshotting)
recorded by the sidecars, nor a breakdown by CSI method and gRPC status code. Storage
vendors publish dashboards for their own products, and individual drivers
such as the vSphere CSI driver [@VSphereCSI] expose additional metrics of
their own, but these are specific to one driver and are not comparable across
drivers. We are not aware of a maintained, driver-independent dashboard and
rule set for CSI operation metrics, nor of a tool that synthesises these
metrics for testing.

Contributing the dashboard to kubernetes-mixin was considered. That project
targets metrics present in every cluster, whereas sidecar metrics are exposed
on ports chosen by each driver's deployment and need per-driver scrape
configuration, and the mock generator and driver profiles fall outside its
scope. A separate project that can be deployed alongside any existing
Prometheus installation was the better fit.

<!-- TODO (author): verify the claims in this section against the current
kubernetes-mixin and any other tools you know of, and cite them. -->

# Software design

The design follows from one constraint: the generic view must work for any
driver without modification. The operations dashboard and the recording rules
are restricted to `csi_sidecar_operations_seconds`, and an automated test
fails if a panel in that dashboard queries any other metric or a label the
metric does not carry. Vendor-specific metrics are kept out of the generic
view and placed in *driver profiles*, each of which adds scrape jobs and
dashboards for one driver. This trades depth for portability in the generic
view, and recovers the depth where a profile exists; a profile for the vSphere
CSI driver is included.

The stack is delivered as plain Kubernetes manifests assembled with Kustomize
rather than as an operator or a Helm chart. This keeps every scrape target,
rule and dashboard readable in the repository, which matters when the
configuration itself is part of a study's method, at the cost of some manual
editing during installation.

The mock exporter favours control over realism. It does not replay recorded
traces. It draws operation outcomes and latencies from per-scenario
distributions, which makes the expected error rate of each scenario known in
advance and lets tests assert that the generator, the rules and the dashboards
agree. The recording rules are covered by promtool unit tests; these exposed,
and now guard against, an error-rate rule that divided each series by itself.
All checks run in continuous integration, and the complete stack starts
locally with a single Docker Compose command so that reviewers and users can
verify it without a cluster. A small React application is included as an
alternative front end; at present it displays embedded sample data only.

# Research impact statement

<!-- TODO (author): this section must contain specific, verifiable evidence;
JOSS does not accept aspirational statements. Replace this comment with what
actually applies, for example:
  - publications, preprints, theses or talks that used the software (cite them);
  - groups or projects that have deployed it, with links to public issues,
    pull requests or discussions from people outside the author team;
  - measurements you made with it on real clusters, with reproducible
    materials (configuration, seeds, scripts) published in the repository;
  - releases, an archived DOI (e.g. Zenodo) and download or usage figures.
If none of these exist yet, the submission is not ready. -->

# AI usage disclosure

Generative AI was used in preparing this submission. Claude Code (Anthropic,
model Claude Fable 5.2) was used in December 2026 to write the automated test
suite and continuous integration configuration, to refactor the mock exporter
for seeded, testable generation, to correct the error-rate recording rule, to
draft the contribution guidelines, changelog and related repository
documents, and to draft this paper.

<!-- TODO (author): (1) state whether and how AI tools were used for the
original v0.1.0 code, dashboards and documentation; (2) keep the following
sentence only once it is true: "The author reviewed, edited and validated all
AI-assisted output and made the core design decisions." -->

# Acknowledgements

<!-- TODO (author): funding and acknowledgements, or state that there are none. -->

# References
