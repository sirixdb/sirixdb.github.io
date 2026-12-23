---
layout: documentation
doctitle: Documentation
title: SirixDB - Documentation
description: "Introduction to SirixDB: why it keeps every revision of your data, how it versions pages, and links to the API documentation and publications."
---

[Edit document on Github](https://github.com/sirixdb/sirixdb.github.io/edit/master/docs/index.md)

[Go directly to the API documentation](#api-documentation) or [to the publications](#publications).

## Introduction
Usually, database systems either overwrite data in place or do a copy-on-write operation followed by removing the outdated data. The latter may be some time later from a background process. Data, however, naturally evolves. It is often of great value to keep the history of our data. For instance, we might record an employee's payroll on the first of March in 2019. Let’s say it’s 5000€ / month. Then as of the fifteenth of April, we noticed that the recorded payroll was wrong and corrected it to 5300€. Now, what’s the answer to what the salary was on March, first in 2019? Database Systems, which only preserve the most recent version, don’t even know that the payroll wasn’t right. Our answer to this question depends on the most authoritative source: the record or reality. The fact that they disagree effectively splits this payroll event into two tracks of time, rendering neither source entirely accurate. Temporal database systems such as SirixDB help answer questions such as these easily. We provide at all times the transaction time, which SirixDB sets, once a transaction commits (when is a fact valid in the database / the record). Application or valid time has to be set by the application itself (when is a fact valid in the real world/reality?).

### Data Audits
Thus, one usage scenario for SirixDB is data auditing. It is designed to retain committed resource revisions. It keeps track of past revisions in a specialized index structure for (bi)temporal data. SirixDB uses a novel sliding snapshot versioning algorithm to version data pages by default. See the [versioning strategies](/docs/architecture.html#sliding-snapshot-versioning) for fragment reconstruction trade-offs.
Copy-on-write shares unchanged pages between revisions. A commit stores fragments
of affected record pages; the selected versioning strategy determines which
records those fragments include. The open-source engine preserves past revisions. A single read-write transaction appends data at all times. You can revert a resource to a specific revision and commit changes based on this version. All revisions in-between will be accessible for data audits. Thus, SirixDB can support answering questions such as who changed what and when.

### Time Travel queries
Data audits are about how specific records have changed. Time Travel queries can answer questions like these. However, they also allow reconstructing records as they looked at a particular time or during a specific period. They also help us to analyze how the whole document changed over time. We might want to analyze the past to predict the future. Through additional temporal JSONiq functions and XPath axes as well as XQuery functions, SirixDB encourages you to look into how your data has evolved.

### Fixing Application or Human Errors
For all of the use cases we mentioned earlier: We can revert to a specific time when everything was in a known good state and commit the revision again. Or we might select a particular record, correct the error and commit a new revision.

## SirixDB
SirixDB stores versioned JSON/XML nodes and shares unchanged pages between revisions. Currently, we provide several APIs which are layered. A very low-level page-API, which handles the storage and retrieval of records on a per page-fragment level.  A transactional cursor-based API to store and navigate through records (currently XML and JSON nodes) on top. A [DOM-alike node layer](/docs/dom-alike-api.html#working-with-nodes), which Brackit, a sophisticated XQuery processor, uses. And last but not least, a RESTful asynchronous HTTP-API. SirixDB provides

1. The current revision of the resource or any subset thereof
2. The full revision history of the resource or any subset thereof
3. The full modification history of the resource or any subset thereof

SirixDB not only supports all XPath axes to query a resource in one revision but also temporal axes, which facilitate navigation in time. A resource's transactional cursor can be started by specifying a specific revision number or by a given point in time. The latter starts a transaction on the revision number which was committed closest to the given timestamp.

<div class="img_container">
![SirixDB Sunburst Visualization](/images/gui-sunburst.png){: class="docs-overview-image"} ![SirixDB Diff View](/images/gui-diff-view.png){: class="docs-overview-image"}
</div>

You may find a quick overview of the [main features](/docs/features.html) useful. See also [how SirixDB compares](/docs/comparison.html) to XTDB, event sourcing, and Git-for-data tools.

### API Documentation
We provide several APIs to interact with SirixDB.

1. The [transactional cursor API](/docs/transactional-cursor-api.html) is a powerful low-level API.
2. On top of this API, we built a [Brackit.io](https://github.com/sirixdb/brackit) binding for the [DOM-alike API](/docs/dom-alike-api.html) and [JSONiq API](/docs/jsoniq-api.html).
3. We provide a powerful, asynchronous, non-blocking [RESTful-API](/docs/rest-api.html) to interact with a SirixDB HTTP server. Authorization is done via Keycloak.

See [JSONiq Update Patterns](/docs/jsoniq-update-patterns.html) for examples of editing nested JSON and reading earlier revisions.

### Publications
Articles published on Baeldung:
- [A Guide to SirixDB](https://www.baeldung.com/sirix)

Articles published on Medium:
- [Asynchronous, Temporal  REST With Vert.x, Keycloak and Kotlin](https://medium.com/hackernoon/asynchronous-temporal-rest-with-vert-x-keycloak-and-kotlin-coroutines-217b25756314)
- [Pushing Database Versioning to Its Limits by Means of a Novel Sliding Snapshot Algorithm and Efficient Time Travel Queries](https://medium.com/sirixdb-sirix-io-how-we-built-a-novel-temporal/why-and-how-we-built-a-temporal-database-system-called-sirixdb-open-source-from-scratch-a7446f56f201)
- [How we built an asynchronous, temporal RESTful API based on Vert.x, Keycloak and Kotlin/Coroutines for Sirix.io (Open Source)](https://medium.com/sirixdb-sirix-io-how-we-built-a-novel-temporal/how-we-built-an-asynchronous-temporal-restful-api-based-on-vert-x-4570f681a3)
- [Why Copy-on-Write Semantics and Node-Level-Versioning are Key to Efficient Snapshots](https://hackernoon.com/sirix-io-why-copy-on-write-semantics-and-node-level-versioning-are-key-to-efficient-snapshots-754ba834d3bb)

SirixDB was forked from Treetank (which is not maintained anymore), but it was subject to some publications as a university project.

A lot of the ideas still are based on the Ph.D. thesis of Marc Kramis: [Evolutionary Tree-Structured Storage: Concepts, Interfaces, and Applications](https://kops.uni-konstanz.de/handle/123456789/27695)

As well as from Sebastian Graft's work and thesis: [Flexible Secure Cloud Storage](https://kops.uni-konstanz.de/handle/123456789/27250)

Other publications include:

- [Versatile Key Management for Secure Cloud Storage](https://nbn-resolving.de/urn:nbn:de:bsz:352-200971) (DISCCO12)
- [A legal and technical perspective on secure cloud Storage](https://nbn-resolving.de/urn:nbn:de:bsz:352-192389) (DFN Forum12)
- [A Secure Cloud Gateway based upon XML and Web Services](https://nbn-resolving.de/urn:nbn:de:bsz:352-154112) (ECOWS11, PhD Symposium)
- [Treetank, Designing a Versioned XML Storage](https://nbn-resolving.de/urn:nbn:de:bsz:352-opus-126912) (XMLPrague11)
- [Hecate, Managing Authorization with RESTful XML](https://nbn-resolving.de/urn:nbn:de:bsz:352-126237) (WS-REST11)
- [Rolling Boles, Optimal XML Structure Integrity for Updating Operations](https://nbn-resolving.de/urn:nbn:de:bsz:352-126226) (WWW11, Poster)
- [JAX-RX - Unified REST Access to XML Resources](https://nbn-resolving.de/urn:nbn:de:bsz:352-opus-120511) (TechReport10)
- [Integrity Assurance for RESTful XML](https://nbn-resolving.de/urn:nbn:de:bsz:352-opus-123507)  (WISM100)
- [Temporal REST, How to really exploit XML](https://nbn-resolving.de/urn:nbn:de:bsz:352-opus-84476) (IADIS WWW/Internet08)
- [Distributing XML with focus on parallel evaluation](https://nbn-resolving.de/urn:nbn:de:bsz:352-opus-84487) (DBISP2P08)

### Roadmap

See the [source roadmap](https://github.com/sirixdb/sirix/blob/main/ROADMAP.md)
for planned work; plans do not describe shipping capabilities.
