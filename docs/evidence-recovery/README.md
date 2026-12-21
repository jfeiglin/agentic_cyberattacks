# Reviewing the 45 open observations

The [mapping audit](../mapping-audit/evidence.csv) left 45 observations in 14 records without a review date. We checked all 45 against available evidence. We narrowed claims when a source established only a question, a request, a configuration or an opportunity. **All 7,358 steps have review dates. The reports leave 1,808 outcomes unknown.** These are counts before excluding repeated reports of the same event.

The [evidence ledger](evidence.csv) traces every original ID from [the starting revision](https://github.com/jfeiglin/agentic_cyberattacks/tree/7ec6fac14789fbfda9fc2faae7d5a4321dfc6f49) to its current ID, source passage, classifications and reviewed claim. Filter out rows marked `split` to see the 45 original IDs. Count each `current` ID once for record totals and exclude rows with `same_as` for operation totals.

## What the evidence supports

| Evidence | Original IDs | Findings and limits |
|---|---:|---|
| [BI.ZONE slides](../../data/sources/S643.yaml) | 17 | C514 distinguishes three workers, a question about credential reuse and separate automation paths. Runner execution is documented. The workflow’s execution and any login using existing credentials remain unknown. C515 identifies three model families and step-by-step human direction. The diagram gives no separate results for the paths or tasks. |
| [CERT-UA advisory 16039](https://cert.gov.ua/article/6284730) | 8 | The rendered narrative and indicators establish use of a compromised mailbox and infrastructure. C681 repeats the Ukrainian observations in C682. Delivery, filenames and identity queries alone cannot establish user action, deception or returned data. |
| [RED Security and CICADA8](../../data/sources/S1259.yaml) | 6 | C845 documents staging, a working channel and data arriving on attacker servers. The port describes the same channel. Its disguise, exploitation of a trusted relationship and the transport used to transfer data lack confirmation. |
| [GCIT](https://gcit.com.au/wp-json/wp/v2/posts/20811) | 2 | C038 counts one Cloud Backup sign-in under two mappings. The unused token belongs to that sign-in. Earlier Partner Portal authentication, rejected information requests and management app failures are distinct. |
| [Multica](../../data/sources/S341.yaml) and [Eyal Sela](../../data/sources/S342.yaml) | 3 | Mirrors reproduce the original posts. C345 distinguishes access to configurations from inferred acquisition of exposed keys. C346 documents use of disposable identities, with the mailbox creator unknown. |
| [ANY.RUN public preview](https://intelligence.any.run/reports/11-26-hermes-bot) | 2 | C546 separates observed poller installations from the later implant’s approval settings. Reduced approvals are a client finding. The public text leaves individual command results and model safeguard behavior unresolved. The restricted report was not used. |
| [Positive Technologies slides](../../data/sources/S903.yaml) | 2 | C628 shows identity and network requests. Status codes and response sizes do not reveal the information returned. |
| [cyber_Folks statement](../../data/sources/S1230.yaml) | 2 | The publisher’s feed confirms CRM entry and removal of hostile website accounts in C821. Collection of the readable list, account privileges and the number of sites affected are unknown. |
| [Hostinger](../../data/sources/S887.yaml) | 1 | Removal establishes that scheduled tasks existed in C621. Actual execution is unknown. The provider reports 430 affected accounts and commands on 10. The secondary source’s 399 and 11 remain attributed separately. |
| [Weekly Hankook](../../data/sources/S1749.yaml) | 1 | The archived hearing coverage independently supports the second intrusion in C010 and the count of 81 additional people. The original S1517 was unavailable. The change of address alone cannot establish a proxy. |
| [Orlando Sentinel](../../data/sources/S726.yaml) | 1 | The archived original behind the Yahoo copy supports public record access in C550. Confidential exposure and storage location are unresolved. |

## Counting the reviewed actions

The ledger contains 43 retained IDs, two joins and seven additional parts. C038/step-002 and C845/step-008 are reserved in their records. Each points to an existing action in the ledger. The seven additional parts come from C038 (three), C514 (three) and C821 (one).

| Review population | Steps | Succeeded | Blocked | Failed | Unknown |
|---|---:|---:|---:|---:|---:|
| Distinct current IDs | 50 | 25 | 1 | 1 | 23 |
| After excluding two parent repeats | 48 | 23 | 1 | 1 | 23 |

Of the 23 successes after removing repeats, 19 are reported and four inferred. Inferences cover key acquisition, disposable address availability, scheduled task placement and server acquisition. Performers remain unknown for 28 of the 48 observations. These counts reconcile the review. Use the [charts by tactic](../step-charts/README.md) for comparisons.

The review also corrects previously dated observations alongside the open ones. C621/step-001, 003 and 004 now cite the provider. C845/step-001 and 006 preserve the investigators’ uncertainty about panel development and AI participation. The [safeguard migration](../safeguard-migration/README.md) predates the new C546 client finding. The updated register contains 309 assessments and 205 links to steps.

## Recovering the source material

Open the `archive_url` in the source record for the two slide decks, the RED Security release and the two newspaper archives. The PDF hashes cover the complete downloads. The advisory requires a rendered page. The GCIT article is also public through WordPress, and the [cyber_Folks feed](https://cyberfolks.pl/feed/) carried the full statement on 20 December 2026. Syndications and mirrors count as copies of one source.

For the Common Crawl captures, request the inclusive byte range from the linked WARC file on `data.commoncrawl.org`. Decompress the returned gzip member and extract the HTTP body. The SHA-256 in each YAML record covers that body, excluding WARC framing.

| Source | Capture UTC | WARC file | Bytes |
|---|---|---|---|
| S044 | 2026-11-17 22:36:40 | [CC-MAIN-2026-47](https://data.commoncrawl.org/crawl-data/CC-MAIN-2026-47/segments/1793958861373.64/warc/CC-MAIN-20261117220636-20261118010636-00056.warc.gz) | 217595037–217765597 |
| S887 | 2026-12-12 14:52:24 | [CC-MAIN-2026-51](https://data.commoncrawl.org/crawl-data/CC-MAIN-2026-51/segments/1796107177196.70/warc/CC-MAIN-20261212130215-20261212160215-00388.warc.gz) | 855295224–855348227 |

## Reconciliation

Run at this review revision with the starting commit available in Git history. The first check compares all 45 IDs, joins, splits, dated observations, evidence and mapping exports. The second checks the published chart calculations and regression cases.

```sh
uv run acr build
uv run python docs/evidence-recovery/reconcile.py
uv run --extra viz acr viz --out build/visuals
uv run python docs/step-charts/reconcile.py
```
