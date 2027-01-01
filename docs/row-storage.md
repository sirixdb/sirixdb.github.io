---
layout: documentation
doctitle: Row Storage
title: SirixDB - Row Storage
description: "A new way for SirixDB to store similar data: write the common description once, keep only the values in rows, and walk through everything with less work. Explained with four contracts."
---

<style>
.docs-content .row-pair { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 2.5rem; cursor: default; }
.docs-content .row-narrow { display: block; max-width: 560px; margin-inline: auto; }
@media (max-width: 1100px) { .docs-content .row-pair { grid-template-columns: minmax(0, 440px); justify-content: center; } }
.docs-content .row-pair svg { overflow: visible; }
@media (max-width: 600px) { .docs-content th, .docs-content td { padding: 0.5rem; overflow-wrap: normal; } }
</style>

[Edit this page on GitHub](https://github.com/sirixdb/sirixdb.github.io/edit/master/docs/row-storage.md)

This page explains a new way for SirixDB to store data on disk. It writes down
only once what many similar items have in common. You will see why reading everything
then takes less work, and why saving a change stays small.

**Status:** development work planned for SirixDB 1.0. It is not on SirixDB's
main branch or part of a release yet. This page describes that development work.

## An example: four contracts

Here is a list of four contracts. Each one has the same four fields.

```json
[ {"id": 101, "customer": "Meyer", "signed": "2026-01-05", "active": true},
  {"id": 102, "customer": "Kurz",  "signed": "2026-01-07", "active": false},
  {"id": 103, "customer": "Meyer", "signed": "2026-01-07", "active": true},
  {"id": 104, "customer": "Meyer", "signed": "2026-01-12", "active": true} ]
```

SirixDB stores this list as a tree. Each part of the tree is a **node**: the
list, a contract, or a field with its value. Every node has a number.

<svg viewBox="0 0 360 294" fill="none" xmlns="http://www.w3.org/2000/svg" class="row-narrow" style="width:100%;max-width:560px;" role="img" aria-label="The example as a tree with 21 numbered nodes. Node 1 is the list. Below it are four contracts, nodes 2, 7, 12 and 17. Each contract has four fields: id, customer, signed and active.">
  <rect x="140" y="6" width="80" height="28" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="180" y="25" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">1 list</text>
  <path d="M180 34V46H46V58" stroke="#9ca3af" stroke-width="1"/>
  <rect x="4" y="58" width="85" height="28" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="46" y="77" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">2 contract</text>
  <line x1="46" y1="86" x2="46" y2="96" stroke="#9ca3af"/>
  <rect x="4" y="96" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="46" y="113" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">3 id</text>
  <text x="46" y="130" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">101</text>
  <line x1="46" y1="138" x2="46" y2="146" stroke="#9ca3af"/>
  <rect x="4" y="146" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="46" y="163" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">4 customer</text>
  <text x="46" y="180" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">Meyer</text>
  <line x1="46" y1="188" x2="46" y2="196" stroke="#9ca3af"/>
  <rect x="4" y="196" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="46" y="213" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">5 signed</text>
  <text x="46" y="230" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">2026-01-05</text>
  <line x1="46" y1="238" x2="46" y2="246" stroke="#9ca3af"/>
  <rect x="4" y="246" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="46" y="263" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">6 active</text>
  <text x="46" y="280" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">true</text>
  <path d="M180 34V46H135V58" stroke="#9ca3af" stroke-width="1"/>
  <rect x="93" y="58" width="85" height="28" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="135" y="77" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">7 contract</text>
  <line x1="135" y1="86" x2="135" y2="96" stroke="#9ca3af"/>
  <rect x="93" y="96" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="135" y="113" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">8 id</text>
  <text x="135" y="130" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">102</text>
  <line x1="135" y1="138" x2="135" y2="146" stroke="#9ca3af"/>
  <rect x="93" y="146" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="135" y="163" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">9 customer</text>
  <text x="135" y="180" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">Kurz</text>
  <line x1="135" y1="188" x2="135" y2="196" stroke="#9ca3af"/>
  <rect x="93" y="196" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="135" y="213" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">10 signed</text>
  <text x="135" y="230" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">2026-01-07</text>
  <line x1="135" y1="238" x2="135" y2="246" stroke="#9ca3af"/>
  <rect x="93" y="246" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="135" y="263" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">11 active</text>
  <text x="135" y="280" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">false</text>
  <path d="M180 34V46H224V58" stroke="#9ca3af" stroke-width="1"/>
  <rect x="182" y="58" width="85" height="28" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="224" y="77" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">12 contract</text>
  <line x1="224" y1="86" x2="224" y2="96" stroke="#9ca3af"/>
  <rect x="182" y="96" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="224" y="113" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">13 id</text>
  <text x="224" y="130" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">103</text>
  <line x1="224" y1="138" x2="224" y2="146" stroke="#9ca3af"/>
  <rect x="182" y="146" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="224" y="163" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">14 customer</text>
  <text x="224" y="180" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">Meyer</text>
  <line x1="224" y1="188" x2="224" y2="196" stroke="#9ca3af"/>
  <rect x="182" y="196" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="224" y="213" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">15 signed</text>
  <text x="224" y="230" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">2026-01-07</text>
  <line x1="224" y1="238" x2="224" y2="246" stroke="#9ca3af"/>
  <rect x="182" y="246" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="224" y="263" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">16 active</text>
  <text x="224" y="280" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">true</text>
  <path d="M180 34V46H313V58" stroke="#9ca3af" stroke-width="1"/>
  <rect x="271" y="58" width="85" height="28" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="313" y="77" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">17 contract</text>
  <line x1="313" y1="86" x2="313" y2="96" stroke="#9ca3af"/>
  <rect x="271" y="96" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="313" y="113" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">18 id</text>
  <text x="313" y="130" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">104</text>
  <line x1="313" y1="138" x2="313" y2="146" stroke="#9ca3af"/>
  <rect x="271" y="146" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="313" y="163" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">19 customer</text>
  <text x="313" y="180" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">Meyer</text>
  <line x1="313" y1="188" x2="313" y2="196" stroke="#9ca3af"/>
  <rect x="271" y="196" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="313" y="213" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">20 signed</text>
  <text x="313" y="230" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">2026-01-12</text>
  <line x1="313" y1="238" x2="313" y2="246" stroke="#9ca3af"/>
  <rect x="271" y="246" width="85" height="42" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="313" y="263" text-anchor="middle" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">21 active</text>
  <text x="313" y="280" text-anchor="middle" fill="#e8e6e3" font-size="12.5" font-weight="600" font-family="Inter,sans-serif">true</text>
</svg>

The list is node 1. The first contract is node 2, and its fields are
nodes 3 to 6. In total there are 21 nodes.

## Two ways to store them

SirixDB keeps nodes on pages. A **page** is a block of up to 1,024 neighbouring
nodes that is read and saved together.

**Node form (NodeStore).** This is what SirixDB uses today. Each node has its own
**record**, which is its entry on the page. The record holds a description of
the node: what kind of node it is, its field name, and its links. A **link**
leads to a related node, such as the next one. After the description comes the
value.

Look at the customer fields. Their descriptions say the same thing four times.
Only the names Meyer and Kurz differ.

**Row form (RowStore).** This is the new way. Think of a printed paper form.
The printed text is the same on every copy, and only the handwriting differs.

- A **shape** is the printed part. It is the description that similar contracts
  share: the node kinds, field names, value types, their order and the links
  between them. It is stored once.
- A **row** is the handwritten part. It holds the values of one contract and
  says which shape it belongs to.

All four contracts can share the links too, because a shape writes a link as a
distance. "The next field is one node further" is true in every contract.

<div class="diagram-frame row-pair" role="img" aria-label="Two ways to store the contracts, side by side. Node form: every node has its own record, and the description is repeated in every record. Row form: the description is written once as shape 1, followed by four rows that hold only the values.">
<svg viewBox="0 0 360 362" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <text x="0" y="18" text-anchor="start" fill="#e8e6e3" font-size="15" font-weight="600" font-family="Inter,sans-serif">Node form</text>
  <text x="0" y="38" text-anchor="start" fill="#9ca3af" font-size="13" font-weight="400" font-family="Inter,sans-serif">One record for each node</text>
  <text x="36" y="62" text-anchor="start" fill="#F47B20" font-size="12" font-weight="400" font-family="Inter,sans-serif">description</text>
  <text x="262" y="62" text-anchor="start" fill="#42B6F0" font-size="12" font-weight="400" font-family="Inter,sans-serif">value</text>
  <text x="22" y="86" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">2</text>
  <rect x="32" y="70" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="86" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">contract, 4 fields, links</text>
  <text x="22" y="111" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">3</text>
  <rect x="32" y="95" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="111" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">id, links</text>
  <rect x="254" y="95" width="100" height="22" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="262" y="111" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">101</text>
  <text x="22" y="136" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">4</text>
  <rect x="32" y="120" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="136" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">customer, links</text>
  <rect x="254" y="120" width="100" height="22" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="262" y="136" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">Meyer</text>
  <text x="22" y="161" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">5</text>
  <rect x="32" y="145" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="161" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">signed, links</text>
  <rect x="254" y="145" width="100" height="22" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="262" y="161" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">2026-01-05</text>
  <text x="22" y="186" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">6</text>
  <rect x="32" y="170" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="186" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">active, links</text>
  <rect x="254" y="170" width="100" height="22" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="262" y="186" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">true</text>
  <text x="22" y="219" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">7</text>
  <rect x="32" y="203" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="219" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">contract, 4 fields, links</text>
  <text x="22" y="244" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">8</text>
  <rect x="32" y="228" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="244" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">id, links</text>
  <rect x="254" y="228" width="100" height="22" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="262" y="244" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">102</text>
  <text x="22" y="269" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">9</text>
  <rect x="32" y="253" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="269" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">customer, links</text>
  <rect x="254" y="253" width="100" height="22" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="262" y="269" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">Kurz</text>
  <text x="22" y="294" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">10</text>
  <rect x="32" y="278" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="294" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">signed, links</text>
  <rect x="254" y="278" width="100" height="22" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="262" y="294" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">2026-01-07</text>
  <text x="22" y="319" text-anchor="end" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">11</text>
  <rect x="32" y="303" width="216" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="40" y="319" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">active, links</text>
  <rect x="254" y="303" width="100" height="22" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="262" y="319" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">false</text>
  <text x="32" y="350" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">The same again for contracts 103, 104</text>
</svg>
<svg viewBox="0 0 360 362" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <text x="0" y="18" text-anchor="start" fill="#e8e6e3" font-size="15" font-weight="600" font-family="Inter,sans-serif">Row form</text>
  <text x="0" y="38" text-anchor="start" fill="#9ca3af" font-size="13" font-weight="400" font-family="Inter,sans-serif">One shape, then one row for each contract</text>
  <text x="0" y="62" text-anchor="start" fill="#F47B20" font-size="12" font-weight="400" font-family="Inter,sans-serif">shape 1: the description, written once</text>
  <rect x="0" y="70" width="354" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="8" y="86" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">contract, 4 fields</text>
  <rect x="0" y="95" width="354" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="8" y="111" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">id, links</text>
  <rect x="0" y="120" width="354" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="8" y="136" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">customer, links</text>
  <rect x="0" y="145" width="354" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="8" y="161" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">signed, links</text>
  <rect x="0" y="170" width="354" height="22" rx="4" fill="rgba(244,123,32,0.15)" stroke="#F47B20" stroke-width="1.5"/>
  <text x="8" y="186" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">active, links</text>
  <text x="0" y="222" text-anchor="start" fill="#42B6F0" font-size="12" font-weight="400" font-family="Inter,sans-serif">rows: the values</text>
  <rect x="0" y="230" width="354" height="25" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="8" y="247" text-anchor="start" fill="#F47B20" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">shape 1</text>
  <line x1="72" y1="230" x2="72" y2="255" stroke="#42B6F0" stroke-width="1"/>
  <text x="80" y="247" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">101</text>
  <line x1="116" y1="230" x2="116" y2="255" stroke="#42B6F0" stroke-width="1"/>
  <text x="124" y="247" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">Meyer</text>
  <line x1="182" y1="230" x2="182" y2="255" stroke="#42B6F0" stroke-width="1"/>
  <text x="190" y="247" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">2026-01-05</text>
  <line x1="280" y1="230" x2="280" y2="255" stroke="#42B6F0" stroke-width="1"/>
  <text x="288" y="247" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">true</text>
  <rect x="0" y="260" width="354" height="25" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="8" y="277" text-anchor="start" fill="#F47B20" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">shape 1</text>
  <line x1="72" y1="260" x2="72" y2="285" stroke="#42B6F0" stroke-width="1"/>
  <text x="80" y="277" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">102</text>
  <line x1="116" y1="260" x2="116" y2="285" stroke="#42B6F0" stroke-width="1"/>
  <text x="124" y="277" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">Kurz</text>
  <line x1="182" y1="260" x2="182" y2="285" stroke="#42B6F0" stroke-width="1"/>
  <text x="190" y="277" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">2026-01-07</text>
  <line x1="280" y1="260" x2="280" y2="285" stroke="#42B6F0" stroke-width="1"/>
  <text x="288" y="277" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">false</text>
  <rect x="0" y="290" width="354" height="25" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="8" y="307" text-anchor="start" fill="#F47B20" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">shape 1</text>
  <line x1="72" y1="290" x2="72" y2="315" stroke="#42B6F0" stroke-width="1"/>
  <text x="80" y="307" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">103</text>
  <line x1="116" y1="290" x2="116" y2="315" stroke="#42B6F0" stroke-width="1"/>
  <text x="124" y="307" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">Meyer</text>
  <line x1="182" y1="290" x2="182" y2="315" stroke="#42B6F0" stroke-width="1"/>
  <text x="190" y="307" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">2026-01-07</text>
  <line x1="280" y1="290" x2="280" y2="315" stroke="#42B6F0" stroke-width="1"/>
  <text x="288" y="307" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">true</text>
  <rect x="0" y="320" width="354" height="25" rx="4" fill="rgba(66,182,240,0.15)" stroke="#42B6F0" stroke-width="1.5"/>
  <text x="8" y="337" text-anchor="start" fill="#F47B20" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">shape 1</text>
  <line x1="72" y1="320" x2="72" y2="345" stroke="#42B6F0" stroke-width="1"/>
  <text x="80" y="337" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">104</text>
  <line x1="116" y1="320" x2="116" y2="345" stroke="#42B6F0" stroke-width="1"/>
  <text x="124" y="337" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">Meyer</text>
  <line x1="182" y1="320" x2="182" y2="345" stroke="#42B6F0" stroke-width="1"/>
  <text x="190" y="337" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">2026-01-12</text>
  <line x1="280" y1="320" x2="280" y2="345" stroke="#42B6F0" stroke-width="1"/>
  <text x="288" y="337" text-anchor="start" fill="#e8e6e3" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">true</text>
</svg>
</div>

In our example the shape takes 34 bytes. The sixteen values together take
4 bytes, plus the two names and a few bytes that say where counting starts.

How can they be so small? For ids and dates, SirixDB notes the smallest value
and then only how far each one is from it. The ids become 0, 1, 2 and 3. Each
name is written once, and the rows only say which of the two it is. True or
false needs a single bit, the smallest unit a computer stores.

## A walk through everything

Sometimes SirixDB has to visit every node, for example to export a list. We call
this a **walk**, or descendant traversal. It starts at the list and goes to node 2,
node 3 and so on up to node 21. That makes 20 moves.

In both forms the walk visits the same nodes in the same order. The moves differ.

<div class="diagram-frame row-pair" role="img" aria-label="The same walk of 20 moves in both forms. Node form: all 20 moves look up a record. Row form: 1 move looks up a row, from node 1 to node 2. 3 moves go to the next row, to nodes 7, 12 and 17. The other 16 moves are steps along the shape inside a row.">
<svg viewBox="0 0 360 394" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <text x="0" y="18" text-anchor="start" fill="#e8e6e3" font-size="15" font-weight="600" font-family="Inter,sans-serif">Node form</text>
  <text x="0" y="38" text-anchor="start" fill="#9ca3af" font-size="13" font-weight="400" font-family="Inter,sans-serif">20 lookups</text>
  <rect x="74" y="56" width="32" height="28" rx="4" fill="rgba(156,163,175,0.1)" stroke="#9ca3af" stroke-width="1.5"/>
  <text x="90" y="75" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">1</text>
  <text x="116" y="75" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">start: the list</text>
  <text x="0" y="127" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">101</text>
  <path d="M90 84V106" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M90 107l-4 -6h8z" fill="#9ca3af"/>
  <rect x="74" y="108" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="90" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">2</text>
  <path d="M107 122H134" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M135 122l-6 -4v8z" fill="#9ca3af"/>
  <rect x="136" y="108" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="152" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">3</text>
  <path d="M169 122H196" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M197 122l-6 -4v8z" fill="#9ca3af"/>
  <rect x="198" y="108" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="214" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">4</text>
  <path d="M231 122H258" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M259 122l-6 -4v8z" fill="#9ca3af"/>
  <rect x="260" y="108" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="276" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">5</text>
  <path d="M293 122H320" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M321 122l-6 -4v8z" fill="#9ca3af"/>
  <rect x="322" y="108" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="338" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">6</text>
  <text x="0" y="179" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">102</text>
  <path d="M338 137V148H90V158" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M90 159l-4 -6h8z" fill="#9ca3af"/>
  <rect x="74" y="160" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="90" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">7</text>
  <path d="M107 174H134" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M135 174l-6 -4v8z" fill="#9ca3af"/>
  <rect x="136" y="160" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="152" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">8</text>
  <path d="M169 174H196" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M197 174l-6 -4v8z" fill="#9ca3af"/>
  <rect x="198" y="160" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="214" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">9</text>
  <path d="M231 174H258" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M259 174l-6 -4v8z" fill="#9ca3af"/>
  <rect x="260" y="160" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="276" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">10</text>
  <path d="M293 174H320" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M321 174l-6 -4v8z" fill="#9ca3af"/>
  <rect x="322" y="160" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="338" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">11</text>
  <text x="0" y="231" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">103</text>
  <path d="M338 189V200H90V210" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M90 211l-4 -6h8z" fill="#9ca3af"/>
  <rect x="74" y="212" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="90" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">12</text>
  <path d="M107 226H134" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M135 226l-6 -4v8z" fill="#9ca3af"/>
  <rect x="136" y="212" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="152" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">13</text>
  <path d="M169 226H196" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M197 226l-6 -4v8z" fill="#9ca3af"/>
  <rect x="198" y="212" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="214" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">14</text>
  <path d="M231 226H258" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M259 226l-6 -4v8z" fill="#9ca3af"/>
  <rect x="260" y="212" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="276" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">15</text>
  <path d="M293 226H320" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M321 226l-6 -4v8z" fill="#9ca3af"/>
  <rect x="322" y="212" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="338" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">16</text>
  <text x="0" y="283" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">104</text>
  <path d="M338 241V252H90V262" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M90 263l-4 -6h8z" fill="#9ca3af"/>
  <rect x="74" y="264" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="90" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">17</text>
  <path d="M107 278H134" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M135 278l-6 -4v8z" fill="#9ca3af"/>
  <rect x="136" y="264" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="152" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">18</text>
  <path d="M169 278H196" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M197 278l-6 -4v8z" fill="#9ca3af"/>
  <rect x="198" y="264" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="214" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">19</text>
  <path d="M231 278H258" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M259 278l-6 -4v8z" fill="#9ca3af"/>
  <rect x="260" y="264" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="276" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">20</text>
  <path d="M293 278H320" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M321 278l-6 -4v8z" fill="#9ca3af"/>
  <rect x="322" y="264" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="338" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">21</text>
  <rect x="4" y="313" width="22" height="18" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="40" y="327" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="400" font-family="Inter,sans-serif">20 moves: look up the record on the page</text>
</svg>
<svg viewBox="0 0 360 394" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <text x="0" y="18" text-anchor="start" fill="#e8e6e3" font-size="15" font-weight="600" font-family="Inter,sans-serif">Row form</text>
  <text x="0" y="38" text-anchor="start" fill="#9ca3af" font-size="13" font-weight="400" font-family="Inter,sans-serif">1 lookup, 3 row changes, 16 steps</text>
  <rect x="74" y="56" width="32" height="28" rx="4" fill="rgba(156,163,175,0.1)" stroke="#9ca3af" stroke-width="1.5"/>
  <text x="90" y="75" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">1</text>
  <text x="116" y="75" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">start: the list</text>
  <text x="0" y="127" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">101</text>
  <path d="M90 84V106" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M90 107l-4 -6h8z" fill="#9ca3af"/>
  <rect x="74" y="108" width="32" height="28" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="90" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">2</text>
  <path d="M107 122H134" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M135 122l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="152" cy="122" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="152" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">3</text>
  <path d="M169 122H196" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M197 122l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="214" cy="122" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="214" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">4</text>
  <path d="M231 122H258" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M259 122l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="276" cy="122" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="276" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">5</text>
  <path d="M293 122H320" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M321 122l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="338" cy="122" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="338" y="127" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">6</text>
  <text x="0" y="179" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">102</text>
  <path d="M338 137V148H90V158" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M90 159l-4 -6h8z" fill="#9ca3af"/>
  <circle cx="90" cy="174" r="15" fill="rgba(66,182,240,0.05)" stroke="#42B6F0" stroke-width="2" stroke-dasharray="4 3"/>
  <text x="90" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">7</text>
  <path d="M107 174H134" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M135 174l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="152" cy="174" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="152" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">8</text>
  <path d="M169 174H196" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M197 174l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="214" cy="174" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="214" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">9</text>
  <path d="M231 174H258" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M259 174l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="276" cy="174" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="276" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">10</text>
  <path d="M293 174H320" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M321 174l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="338" cy="174" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="338" y="179" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">11</text>
  <text x="0" y="231" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">103</text>
  <path d="M338 189V200H90V210" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M90 211l-4 -6h8z" fill="#9ca3af"/>
  <circle cx="90" cy="226" r="15" fill="rgba(66,182,240,0.05)" stroke="#42B6F0" stroke-width="2" stroke-dasharray="4 3"/>
  <text x="90" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">12</text>
  <path d="M107 226H134" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M135 226l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="152" cy="226" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="152" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">13</text>
  <path d="M169 226H196" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M197 226l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="214" cy="226" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="214" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">14</text>
  <path d="M231 226H258" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M259 226l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="276" cy="226" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="276" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">15</text>
  <path d="M293 226H320" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M321 226l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="338" cy="226" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="338" y="231" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">16</text>
  <text x="0" y="283" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">104</text>
  <path d="M338 241V252H90V262" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M90 263l-4 -6h8z" fill="#9ca3af"/>
  <circle cx="90" cy="278" r="15" fill="rgba(66,182,240,0.05)" stroke="#42B6F0" stroke-width="2" stroke-dasharray="4 3"/>
  <text x="90" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">17</text>
  <path d="M107 278H134" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M135 278l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="152" cy="278" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="152" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">18</text>
  <path d="M169 278H196" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M197 278l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="214" cy="278" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="214" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">19</text>
  <path d="M231 278H258" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M259 278l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="276" cy="278" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="276" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">20</text>
  <path d="M293 278H320" stroke="#9ca3af" stroke-width="1.2"/>
  <path d="M321 278l-6 -4v8z" fill="#9ca3af"/>
  <circle cx="338" cy="278" r="15" fill="rgba(66,182,240,0.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="338" y="283" text-anchor="middle" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">21</text>
  <rect x="4" y="313" width="22" height="18" rx="3" fill="rgba(244,123,32,0.3)" stroke="#F47B20" stroke-width="2"/>
  <text x="40" y="327" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="400" font-family="Inter,sans-serif">1 move: look up the row on the page</text>
  <circle cx="15" cy="350" r="10" fill="rgba(66,182,240,.05)" stroke="#42B6F0" stroke-width="2" stroke-dasharray="4 3"/>
  <text x="40" y="355" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="400" font-family="Inter,sans-serif">3 moves: go to the next row</text>
  <circle cx="15" cy="378" r="10" fill="rgba(66,182,240,.25)" stroke="#42B6F0" stroke-width="2"/>
  <text x="40" y="383" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="400" font-family="Inter,sans-serif">16 moves: one step along the shape</text>
</svg>
</div>

**In the node form, every move is a lookup.** SirixDB finds out where the next
record is on the page, goes there and reads its description. It does this 20
times.

**In the row form, 16 of the 20 moves need no lookup.** SirixDB already has the
shape at hand. The shape says what comes next, so SirixDB takes one step along
it. Each contract has four such steps, one to each field.

The other four moves lead to a new contract. The first one is a lookup, because
SirixDB has to find the first row and read its shape. The other three go on to
the next row. It has the same shape, so there is no new description to read.

| | Node form | Row form |
|---|---|---|
| Move to a field | Look up its record | Take one step along the shape |
| Move to the next contract | Look up its record | Go to the next row |
| Find the next node's number | Read it from the record | Add a distance noted once |
| Read a description | At every node | Only when a row has another shape |
| Get a value | Read it from the record | Unpack it from the row |

## What a walk costs

We counted instructions. An **instruction** is one tiny step of the processor,
such as adding two numbers. The drawing shows how many were needed for each node
in a walk through three large data sets.

<svg viewBox="0 0 360 278" fill="none" xmlns="http://www.w3.org/2000/svg" class="row-narrow" style="width:100%;max-width:560px;" role="img" aria-label="Instructions for each node during a whole walk, node form and row form. Contracts: 759 and 397. Web analytics events: 752 and 378. Social media posts: 743 and 424.">
  <defs><pattern id="row-hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="rgba(244,123,32,.15)"/><line x1="0" y1="0" x2="0" y2="7" stroke="#F47B20" stroke-width="3"/></pattern></defs>
  <text x="0" y="16" text-anchor="start" fill="#9ca3af" font-size="13" font-weight="400" font-family="Inter,sans-serif">Instructions for each node (fewer is less work)</text>
  <text x="0" y="44" text-anchor="start" fill="#e8e6e3" font-size="14" font-weight="600" font-family="Inter,sans-serif">Contracts</text>
  <text x="0" y="69" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">node form</text>
  <rect x="72" y="54" width="236.0" height="20" rx="2" fill="url(#row-hatch)" stroke="#F47B20" stroke-width="1"/>
  <text x="316.0" y="69" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">759</text>
  <text x="0" y="95" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">row form</text>
  <rect x="72" y="80" width="123.4" height="20" rx="2" fill="rgba(66,182,240,.55)" stroke="#42B6F0" stroke-width="1"/>
  <text x="203.4" y="95" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">397</text>
  <text x="0" y="128" text-anchor="start" fill="#e8e6e3" font-size="14" font-weight="600" font-family="Inter,sans-serif">Web analytics events</text>
  <text x="0" y="153" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">node form</text>
  <rect x="72" y="138" width="233.8" height="20" rx="2" fill="url(#row-hatch)" stroke="#F47B20" stroke-width="1"/>
  <text x="313.8" y="153" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">752</text>
  <text x="0" y="179" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">row form</text>
  <rect x="72" y="164" width="117.5" height="20" rx="2" fill="rgba(66,182,240,.55)" stroke="#42B6F0" stroke-width="1"/>
  <text x="197.5" y="179" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">378</text>
  <text x="0" y="212" text-anchor="start" fill="#e8e6e3" font-size="14" font-weight="600" font-family="Inter,sans-serif">Social media posts</text>
  <text x="0" y="237" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">node form</text>
  <rect x="72" y="222" width="231.0" height="20" rx="2" fill="url(#row-hatch)" stroke="#F47B20" stroke-width="1"/>
  <text x="311.0" y="237" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">743</text>
  <text x="0" y="263" text-anchor="start" fill="#9ca3af" font-size="12.5" font-weight="400" font-family="Inter,sans-serif">row form</text>
  <rect x="72" y="248" width="131.8" height="20" rx="2" fill="rgba(66,182,240,.55)" stroke="#42B6F0" stroke-width="1"/>
  <text x="211.8" y="263" text-anchor="start" fill="#e8e6e3" font-size="13" font-weight="600" font-family="Inter,sans-serif">424</text>
</svg>

These are counts of work, not times. We have not measured yet how much time the
row form saves.

A program that has opened the data for changes needs more instructions in both
forms. There, the contracts need 2,200 for each node instead of 2,848. That is
about a quarter less, while the drawing shows about half.

## Changing something

Suppose contract 102 becomes active. Its last field, node 11, changes from
`false` to `true`.

Saving a change is called a **commit**. Each commit creates a new **revision**,
which is the state of the data at that moment. Older revisions stay readable.

In both forms, a small update can be saved as a **fragment**: a piece of the page
with the changed nodes. The [sliding snapshot algorithm](/docs/architecture.html#sliding-snapshot-versioning)
also carries forward older records when needed to bound the work of reading a page.
In the row form, the new value of node 11 can be saved as a short row that holds
only this one field. The older rows stay as they are.

When SirixDB reads the page, it puts the fragments together. For each node, the
newest fragment that contains it counts.
Revision 2 shows `true` for contract 102. Revision 1 still shows `false`.

We measured commits that each change one number in one node. The bytes are
everything the file grows by, so they include more than the fragment. The first
number is the existing implementation, the second is the experimental build:

| For each commit | Bytes stored | Instructions, in millions |
|---|---|---|
| Contracts | 4,245 → 3,485 | 53.6 → 29.4 |
| Contracts with unique notes | 4,192 → 3,674 | 44.1 → 30.3 |
| Social media posts | 6,672 → 6,430 | 42.9 → 43.9 |

These compare the existing implementation with the experimental build, which
can keep pages in the node form. Full pages of posts stayed in the node form
in these commit measurements; the table does not mean every page became rows.
See the [measurement details](https://github.com/sirixdb/sirix/blob/claude/row-form-writer-integration-610pm1/docs/ROW_FORM_BUILD.md#what-a-commit-costs).

In the second data set, every contract has a note that no other one has. We have
no such count for the web analytics events.

The posts need slightly more work in the row form. SirixDB often has to prepare their pages in
both forms to see which one is smaller. Loading a whole data set for the first
time needs 3.9&nbsp;% more instructions for the posts and 12.8&nbsp;% more for the
contracts with unique notes. For the other contracts it needs 5.8&nbsp;% less.

These are counts again. How long a commit takes is still to be measured.

## When the node form stays

SirixDB chooses the form for each page when it saves it. You do not have to set
anything.

The node form stays when rows would make the page larger. This happens when:

- the nodes have little in common, so there is nothing to write only once;
- long texts make up almost all of the page.

It also stays where rows are not built yet:

- the data is XML;
- SirixDB stores a checksum for every node. A checksum is a short number that
  shows whether data was changed.

**Your answers stay the same.** SirixDB uses the row form only if it can get every
node back from it exactly. Otherwise it keeps the node form.

**Your history stays the same.** SirixDB can read both forms side by side. One
revision may be saved in the node form and the next in the row form.

## For developers

The walk is `DescendantAxis`. It asks for the first child, then the right sibling,
then a sibling noted on the way down. The cursor behind it,
`AbstractNodeReadOnlyTrx`, knows its row and its place in the shape. A move inside
a row changes only that place. No object is created for a move in either form.

There is still one page class, `KeyValueLeafPage`, with two forms. Row pages are
read in place. A page that is being changed is in the node form in memory, and
the form on disk is chosen at each commit. The source calls the node form the
"slotted" form.

Both forms use ideas from **PAX**, a page layout that keeps the values of one field
together. The node form can hold such a strip for each field. The row form puts the
fields of one contract next to each other, but still chooses the packing for each
field, such as a number range or a dictionary. Long texts can stay in packed
columns.

Not built yet: rows for XML, for stored hashes and for sortable node labels, and a
second compression layer.

Read more:

- [Rules for the row page](https://github.com/sirixdb/sirix/blob/claude/row-form-writer-integration-610pm1/spec/FMT-disk-format.md#fmt-260--row-page)
- [Build notes with all measurements](https://github.com/sirixdb/sirix/blob/claude/row-form-writer-integration-610pm1/docs/ROW_FORM_BUILD.md)
- [Longer explanation](https://github.com/sirixdb/sirix/blob/claude/row-form-writer-integration-610pm1/docs/ROW_FORM_EXPLAINED.md)
