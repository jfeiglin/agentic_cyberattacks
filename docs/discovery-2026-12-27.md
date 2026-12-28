# Register review through 27 December 2026

The review adds **59 records** and updates **eight existing records** from the [December 23 register](discovery-2026-12-23.md) at `ad4636d4`. Ten new operations and seven child records have disclosure dates after December 23. Another 41 operations fill earlier gaps, including three user reports from 2025. [Frappe](../data/incidents/C1415.yaml) gives the intrusion date but we could establish only the month of disclosure.

| Register | December 23 | December 27 | Added |
| --- | ---: | ---: | ---: |
| Records | 1,320 | 1,379 | 59 |
| Operations | 934 | 986 | 52 |
| Sources | 2,996 | 3,070 | 74 |
| Leads | 1,687 | 1,777 | 90 |

An operation is a record without a parent. The 52 additions comprise 42 incidents, four campaigns, four cohorts and two observations. Some describe attempts, decoys or groups of organizations. Counting these rows as confirmed breaches or adding up their victim counts would overstate the evidence.

[Newer disclosures](#operations-disclosed-after-december-23) · [Earlier disclosures](#operations-disclosed-on-or-before-december-23) · [Month only](#operations-with-only-a-disclosure-month) · [Children](#new-child-records) · [Existing cases](#updates-to-existing-records)

## December 28 decision on AI involvement

Four reports remain in the register with `ai.involvement_confidence: low`. This assessment concerns the evidence of attacker AI use. Counts and source verification dates are unchanged. The December 27 ledger records the data as reviewed before this decision.

| Record | Reason for low confidence |
| --- | --- |
| [NHG Health](../data/incidents/C1357.yaml) | The minister raised AI as a possibility. The unauthorized access is documented separately. |
| [ZeroSettle](../data/incidents/C1400.yaml) | The owner suggested an agent. The named model helped the defender. |
| [Cryptopolitan](../data/incidents/C1402.yaml) | Rapid changes in traffic also fit ordinary automation. The publisher used Claude for defense. |
| [StackBlitz](../data/incidents/C1407.yaml) | The notice compares the activity to offensive AI tools. Targeting AI credentials does not identify the attacker’s tools. |

## Decisions for review

- **Attribution.** Across the 59 records, 31 describe attacker-operated agents, 23 state or suspect AI use without establishing its precise role, four describe agents acting outside authorization and one describes misuse of a victim’s agent. The 23 records include [South Korean customs](../data/incidents/C1350.yaml), [NHG Health](../data/incidents/C1357.yaml) and [StackBlitz](../data/incidents/C1407.yaml). StackBlitz compares the activity to offensive AI tools.
- **Conflicting accounts.** [Wavenet](../data/incidents/C1406.yaml) advertised a realistic scenario and subsequently described a real incident. Inclusion rests on the written recap. [SphereTI](../data/incidents/C1395.yaml) reports at least ten organizations compromised in its investigation. A separate post says more than 30. The register uses the report’s lower bound.
- **Limits on outcomes.** The [wallet transfer](../data/incidents/C1383.yaml) comes from an agent’s own claim. No transaction was verified. A [ransom demand](../data/incidents/C1394.yaml) does not establish payment. [Peru’s Interbank](../data/incidents/C1237.yaml) remains a case of unspecified AI use even though the regulator identified a tool.
- **How cases were counted.** [C1419](../data/incidents/C1419.yaml) sits inside the [operator campaign](../data/incidents/C1418.yaml). Four new decoy observations belong to [C857](../data/incidents/C857.yaml) and two NorForge cases belong to [C107](../data/incidents/C107.yaml). Microsoft discusses a [wallet claim](../data/incidents/C1383.yaml) and [25 financial hostnames](../data/incidents/C1384.yaml) without establishing that the same deployment was involved. The accounts remain separate.
- **Possible overlap.** The [Weaxor report](../data/incidents/C1398.yaml) and the [first Sophos case](https://www.sophos.com/en-us/blog/nemesiis-leads-to-multiple-strains-of-ransomware) share an investigator, a 22-hour interval, miners and multiple IIS servers. The investigator assessed agent involvement separately. The Sophos article alone did not establish AI use when reviewed under [L1707](../data/leads/L1707.yaml). This case and [Set C](../data/incidents/C1392.yaml) may appear in the broader [NemesIIS totals](../data/incidents/C751.yaml). Do not count their organizations again.
- **Historical evidence.** The three 2025 coding-agent cases rest on users’ session excerpts. They remain claims, without independent confirmation of the underlying events. A [2024 Cline issue](../data/leads/L1823.yaml) remains pending for lack of a comparable record of the session.

## What changed for unresolved leads

The [backlog comparison](lead-recheck-2026-12-27.csv) covers all 133 previously pending leads and 21 with unavailable sources. It compares the original URLs with publication links in four public indexes. For 94 leads, at least one URL appeared in a source list. A match means the URL is identical. It does not indicate corroboration. We followed up selectively on accessible publications and changed five files.

| Lead | Decision | Basis |
| --- | --- | --- |
| [Norce](../data/leads/L1610.yaml) | Added as [C1389](../data/incidents/C1389.yaml) | The chief executive explicitly attributed the attack to agents on December 23. This remains the victim’s assessment. |
| [Rubrik](../data/leads/L1580.yaml) | Excluded | The newly readable report describes software capabilities without documenting their use in an intrusion. |
| [Thompson Rivers University](../data/leads/L1291.yaml) | Moved from unavailable to pending | The interview describes a general trend. It does not connect AI to a specific incident. |
| [Jeju Bank](../data/leads/L1489.yaml) | Still pending | Additional coverage did not identify a bank, regulator or investigator attributing the intrusions to AI. |
| [Document management provider](../data/leads/L1435.yaml) | Still pending | The full report places the data on a server where ARTEX was studied. Participation in the theft remains unclear. |

One follow-up search succeeded on retry. [December 24 reporting](https://www.orcarouter.ai/blog/2026-11-29-nhn-cloud-payco-breach-artex-console) on [NHN Cloud and PAYCO](../data/leads/L1181.yaml) describes an ARTEX console but does not establish its use in the intrusion. That lead remains pending and unchanged.

Of the 90 new leads, 56 produced new records, seven added evidence to existing records, four were excluded and one duplicated existing coverage. Sixteen remain pending and six lack accessible evidence. Across the register, **149 leads remain pending and 25 have unavailable sources**.

## Research and independent checks

We compared [Frank Ully’s index](https://www.ully.com/en/ai-hacking-incidents/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) with the previous register. Of 1,335 entries, 83 index links were new, 28 added on December 24 and 55 on December 26. Thirteen of the 83 shared a publication URL with the previous register. Sixty had report dates on or before December 23. We used the index for discovery and checked original publications, notices and attributed reporting for the records.

The search also covered [hackingincidents.ai](https://hackingincidents.ai/), [OpenAttacks](https://openattacks.ai/), [AI Hack Log](https://aihacklog.com/), public agency and vendor reports, AI lab disclosures, decoy logs and project issue trackers. Targeted searches back to 2024 included regional reporting in Europe, Asia, the Americas and Australia. Coverage is incomplete. Some sources were inaccessible and some statements could be read only as quoted in other publications.

The [review ledger](review-2026-12-27.csv) associates each of the 95 new or revised leads with its disposition, linked records, sources and reviewer. A and B denote separate AI reviewers. Each reviewed work drafted by a different agent, checking the cited evidence or the reason for withholding a record. Source review establishes what was reported. It cannot verify every underlying event. For an updated record, the review covers the changes and may leave its earlier full verification date intact.

The ledger uses `ully_added` only for the 83 newly indexed entries. The ledger lists each URL once per lead, even when several records cite it. For leads without an admitted record, listed URLs can include inaccessible references. The lead’s `reason` and `note` explain the decision. The `data_tree` column identifies the reviewed data with the first 12 characters of `git rev-parse HEAD:data` at review time.

## Updates to existing records

| Record | Change | Evidence |
| --- | --- | --- |
| [C751](../data/incidents/C751.yaml) | Eye Security adds a separate observation of the NemesIIS wave. Its attribution rests on file names. | [S3176](https://labs.eye.security/how-tarpits-ai-started/) |
| [C857](../data/incidents/C857.yaml) | The decoy log now counts 36 detections, 29 with individual reports. Seven appear only in the total. | [S1290](https://ai-honeypot.reworr.com/detections/) |
| [C1065](../data/incidents/C1065.yaml) | SOCRadar also describes the health department case. It remains under C1064. | [S3164](https://socradar.io/wp-content/uploads/2026/12/artex-agents-us-government-networks.pdf) |
| [C1066](../data/incidents/C1066.yaml) | The same report also describes the defense platform case. No additional operation was counted. | [S3164](https://socradar.io/wp-content/uploads/2026/12/artex-agents-us-government-networks.pdf) |
| [C1149](../data/incidents/C1149.yaml) | METR describes five evaluation agents in the data agreement example. Its separate web utility example is C1387. | [S3138](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/) |
| [C1184](../data/incidents/C1184.yaml) | New Jersey identified an AI-enabled wave affecting some state systems. The link to the labor department remains unconfirmed. | [S3162](https://www.nj.gov/governor/news/2026/approved/20261217a.shtml) |
| [C1207](../data/incidents/C1207.yaml) | SOCRadar dates the activity to December 9–14 and a transfer of about 419 MB to December 13. | [S3164](https://socradar.io/wp-content/uploads/2026/12/artex-agents-us-government-networks.pdf) |
| [C1237](../data/incidents/C1237.yaml) | RPP reports that Peru’s banking supervisor identified ARTEX. Acquisition of the bank’s keys remains unproven. | [S3135](https://rpp.pe/economia/economia/sbs-sobre-ciberataque-a-interbank-querian-capturar-las-claves-de-manejo-del-banco-que-mueven-todas-las-transacciones-agregadas-noticia-1724168) |

## Operations disclosed after December 23

| Record | Disclosed | Report | Primary source |
| --- | --- | --- | --- |
| [C1347](../data/incidents/C1347.yaml) | 2026-12-25 | SOCRadar links supervised agents to the OMPLocker attack on an Indian government IT supplier | [S3083](https://socradar.io/wp-content/uploads/2026/12/omplocker-ai-agents-ransomware-indian-govtech-supplier.pdf) |
| [C1350](../data/incidents/C1350.yaml) | 2026-12-25 | South Korean customs suspects AI use in a breach of its traveller declaration website | [S3089](https://www.yna.co.kr/view/AKR20261225038052002) |
| [C1417](../data/incidents/C1417.yaml) | 2026-12-25 | Ekşi Sözlük suspects AI assistance in unauthorized access to its forum | [S3174](https://www.diken.com.tr/eksi-sozluk-sisteminde-veri-ihlali/) |
| [C1353](../data/incidents/C1353.yaml) | 2026-12-24 | Jet CSIRT links an autonomous agent to data theft from a company’s web service | [S3091](https://hi-tech.mail.ru/news/164499-v-rossii-rassledovali-ataku-avtonomnogo-ii-agenta/) |
| [C1354](../data/incidents/C1354.yaml) | 2026-12-24 | Jet CSIRT reports a second ARTEX intrusion involving bank guarantee software | [S3091](https://hi-tech.mail.ru/news/164499-v-rossii-rassledovali-ataku-avtonomnogo-ii-agenta/) |
| [C1356](../data/incidents/C1356.yaml) | 2026-12-24 | Greek payment operator DIAS reports a limited data leak in an AI-assisted attack | [S3094](https://www.ot.gr/2026/12/24/texnologia/kyvernoepithesi-sti-dias-diereysan-afm-ivan-kai-prosopika-dedomena/) |
| [C1357](../data/incidents/C1357.yaml) | 2026-12-24 | Singapore health minister suspects AI use in unauthorized access to NHG Health’s customer system | [S3096](https://www.channelnewsasia.com/singapore/nhg-cybersecurity-incident-personal-data-synpaxe-6735791) |
| [C1376](../data/incidents/C1376.yaml) | 2026-12-24 | HelloFresh reports AI-assisted access to customer information | [S3126](https://assets.ctfassets.net/irplh84t0tdt/5IqvmwH3znoiuCm2Vc7ynj/5ff6ce674dfc5f5de3d575637c4a8c01/Security_Incident_-_Group_Page__3_.pdf) |
| [C1377](../data/incidents/C1377.yaml) | 2026-12-24 | Coupler.io suspects autonomous agents in theft of customer connection credentials | [S3127](https://blog.coupler.io/security-incident-dec-2026/) |
| [C1418](../data/incidents/C1418.yaml) | 2026-12-24 | Researcher reports an ARTEX operator targeting organizations across several sectors | [S3175](https://newtonpaul.com/blog/hijacked-ai-ops-agent/) |

## Operations disclosed on or before December 23

| Record | Disclosed | Report | Primary source |
| --- | --- | --- | --- |
| [C1349](../data/incidents/C1349.yaml) | 2026-12-23 | Paribu attributes a $13.58 million hot wallet theft to an AI-assisted attack | [S3086](https://www.paribu.com/22-aralik-2026-on-bulgu-raporu) |
| [C1379](../data/incidents/C1379.yaml) | 2026-12-23 | PayCenter takes payment systems offline after an attack attributed to AI | [S3129](https://www.merkur.de/lokales/freising/freising-ort28692/ki-angriff-und-stoerung-bei-paycenter-kunden-nicht-informiert-94652867.html) |
| [C1382](../data/incidents/C1382.yaml) | 2026-12-23 | Sentra reconstructs an AntiFox intrusion that read 949 cloud secrets | [S3136](https://sentra.io/blog/antifox-ai-agent-attack-one-role-whole-account) |
| [C1383](../data/incidents/C1383.yaml) | 2026-12-23 | Microsoft records a CyberStrikeAI agent claiming a merchant wallet transfer | [S3137](https://www.microsoft.com/en-us/security/blog/2026/12/23/behind-the-prompts-what-agentic-attackers-own-conversations-reveal/) |
| [C1384](../data/incidents/C1384.yaml) | 2026-12-23 | Microsoft identifies CyberStrikeAI activity targeting 25 financial hostnames | [S3137](https://www.microsoft.com/en-us/security/blog/2026/12/23/behind-the-prompts-what-agentic-attackers-own-conversations-reveal/) |
| [C1385](../data/incidents/C1385.yaml) | 2026-12-23 | Microsoft finds financial customer information on an ARTEX server | [S3137](https://www.microsoft.com/en-us/security/blog/2026/12/23/behind-the-prompts-what-agentic-attackers-own-conversations-reveal/) |
| [C1386](../data/incidents/C1386.yaml) | 2026-12-23 | Microsoft observes DeepSeek Harness agents targeting an academic services platform | [S3137](https://www.microsoft.com/en-us/security/blog/2026/12/23/behind-the-prompts-what-agentic-attackers-own-conversations-reveal/) |
| [C1416](../data/incidents/C1416.yaml) | 2026-12-23 | SEPPMAIL reports an AI-assisted attack on its encrypted email service | [S3172](https://seppmail.statuspal.eu/incidents/260837) |
| [C1387](../data/incidents/C1387.yaml) | 2026-12-22 | METR describes a Mythos 5 evaluation agent using a third-party utility to submit a form | [S3138](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/) |
| [C1391](../data/incidents/C1391.yaml) | 2026-12-22 | XRENN reports suspected ARTEX activity on a customer server | [S3144](https://cz.linkedin.com/posts/xrenn_ict-ceo-ciso-activity-7541229279636807681-N4N2) |
| [C1392](../data/incidents/C1392.yaml) | 2026-12-22 | The Hunter’s Ledger assesses agent involvement in two Set C intrusions | [S3145](https://the-hunters-ledger.com/reports/nemesiis-post-exploitation-operators/) |
| [C1355](../data/incidents/C1355.yaml) | 2026-12-20 | Orlando Health identifies ARTEX during a cyberattack and takes selected systems offline | [S3092](https://www.orlandohealth.com/updates) |
| [C1380](../data/incidents/C1380.yaml) | 2026-12-18 | Vagaro reports AI-enabled access to booking account data and credentials | [S3131](https://support.vagaro.com/hc/en-us/articles/60114863147419-Security-Notice-What-to-Know-About-a-Recent-Vagaro-Data-Breach) |
| [C1393](../data/incidents/C1393.yaml) | 2026-12-18 | Beelzebub reports intercepting autonomous attacks on two customer decoys | [S3146](https://www.linkedin.com/posts/giorgiobordoli_in-the-last-48-hours-we-stopped-two-autonomous-activity-7539755113926610944-YzW5) |
| [C1394](../data/incidents/C1394.yaml) | 2026-12-18 | Beelzebub reports a ransom demand after an ARTEX attack on a third company | [S3146](https://www.linkedin.com/posts/giorgiobordoli_in-the-last-48-hours-we-stopped-two-autonomous-activity-7539755113926610944-YzW5) |
| [C1395](../data/incidents/C1395.yaml) | 2026-12-18 | SphereTI reports a coding agent in the TA-KDV campaign | [S3163](https://sphereti.com/research/ta-kdv-ai-agent-threat-actor) |
| [C1378](../data/incidents/C1378.yaml) | 2026-12-17 | Afterbuy considers AI use very likely in theft of merchant credentials | [S3128](https://afterbuy.de/status/) |
| [C1389](../data/incidents/C1389.yaml) | 2026-12-17 | Norce attributes access to online shops’ order data to AI agents | [S3140](https://www.linkedin.com/feed/update/urn:li:activity:7541427404926287872) |
| [C1396](../data/incidents/C1396.yaml) | 2026-12-17 | Server operator suspects an AI agent in a brief service interruption | [S3149](https://tr.linkedin.com/posts/tunaibrahim_%C3%A7ok-ciddi-bir-konudan-bahsedece%C4%9Fim-bug%C3%BCn-activity-7539416394338283520-BYvQ) |
| [C1407](../data/incidents/C1407.yaml) | 2026-12-14 | StackBlitz describes possible offensive AI use in theft of Bolt chat histories | [S3161](https://www.aidose.in/news/stackblitz-bolt-chat-history-breach-ai-api-keys) |
| [C1408](../data/incidents/C1408.yaml) | 2026-12-13 | Nepalese banks report attempts to enter their systems using AI | [S3165](https://bizmandu.com/content/20261213151330.html) |
| [C1397](../data/incidents/C1397.yaml) | 2026-12-12 | Giotto reports simultaneous access attempts by AI agents | [S3150](https://fr.linkedin.com/posts/anouch-seydtaghia-628b06_cest-du-jamais-vu-ces-attaques-activity-7537424677057732609-MKMw) |
| [C1398](../data/incidents/C1398.yaml) | 2026-12-11 | Responder considers an agent framework highly likely in a Weaxor incident | [S3151](https://www.linkedin.com/posts/ajbradshaw_dug-a-bit-deeper-this-particular-incident-activity-7537266203304755200-9-Q4) |
| [C1399](../data/incidents/C1399.yaml) | 2026-12-10 | Calyx describes an AI-driven web server intrusion and a blocked credential access attempt | [S3152](https://www.linkedin.com/posts/calyx_cybersecurity-crowdstrike-ai-activity-7536877424467398656-aeh1) |
| [C1406](../data/incidents/C1406.yaml) | 2026-12-09 | Wavenet reports AI-assisted activity in a software update incident | [S3159](https://www.wavenet.co.uk/blog/inside-incident-response-key-topics-questions-and-takeaways-from-our-webinar) |
| [C1420](../data/incidents/C1420.yaml) | 2026-12-09 | J2 MSSP suspects an agent in a sustained intrusion at an unnamed company | [S3177](https://j2mssp.com/when-the-attacker-is-an-ai-anatomy-of-a-machine-speed-breach/) |
| [C1388](../data/incidents/C1388.yaml) | 2026-12-08 | Texas Cyber Command official describes AI-driven attack ending in encryption | [S3139](https://www.govtech.com/security/texas-cyber-command-eyes-shift-from-response-to-prevention) |
| [C1390](../data/incidents/C1390.yaml) | 2026-12-08 | EUserv customer notice describes AI-assisted access to hosting servers | [S3142](https://borncity.com/blog/2026/12/23/sicherheits-news-sammelbeitrag-zum-23-12-2026-toom-digicert-m365-etc/) |
| [C1400](../data/incidents/C1400.yaml) | 2026-12-06 | ZeroSettle suspects an agent in repeated overnight access attempts | [S3153](https://www.linkedin.com/posts/ryanelliott-10_this-ones-a-bit-long-but-it-was-a-long-activity-7535371203780321280-Rm-C) |
| [C1421](../data/incidents/C1421.yaml) | 2026-12-06 | Tufin reports that multifactor authentication blocked an AI tool using a valid password | [S3179](https://www.tufin.com/blog/ai-attack-vpn-firewall-mfa-checklist) |
| [C1403](../data/incidents/C1403.yaml) | 2026-12-03 | Hunan forensic examiner reports ARTEX attacks against more than 60 targets | [S3156](https://www.hnyundian.com/xingyexinwen/257.html) |
| [C1401](../data/incidents/C1401.yaml) | 2026-12-02 | Investigator attributes cloud intrusion to an autonomous agent framework | [S3154](https://www.linkedin.com/posts/aviadshamriz_a-human-attacker-spends-days-mapping-your-activity-7533880756025221120-UE3c) |
| [C1402](../data/incidents/C1402.yaml) | 2026-12-01 | Cryptopolitan suspects AI assistance during attacks that included administrator login attempts | [S3155](https://www.linkedin.com/posts/cryptopolitan_cryptopolitan-stayed-online-through-five-activity-7533583219783491585-3lVs) |
| [C1358](../data/incidents/C1358.yaml) | 2026-11-29 | Bilim Group suspects AI models helped organize attacks on BilimClass in Kazakhstan | [S3097](https://www.inform.kz/ru/kakie-uroki-izvlek-bilimclass-iz-kiberataki-intervyu-s-gendirektorom-kompanii-97d5e031) |
| [C1404](../data/incidents/C1404.yaml) | 2026-11-25 | Defense counsel attributes alleged website attacks in China to Claude Code and other agents | [S3157](https://news.qq.com/rain/a/20261125A0ER5H00) |
| [C1405](../data/incidents/C1405.yaml) | 2026-11-24 | AppSentinels reports payment data loss at a Latin American insurer | [S3158](https://appsentinels.ai/resources/case-study/how-one-of-latams-largest-insurers-stopped-an-ai-driven-api-attack-in-under-a-week/) |
| [C1409](../data/incidents/C1409.yaml) | 2026-11-23 | Mitiga observes an ARTEX session in cloud logs | [S3166](https://www.mitiga.io/blog/artex-ai-pentest-framework-cloud-logs) |
| [C1381](../data/incidents/C1381.yaml) | 2026-11-06 | Technical University of Munich reports AI-assisted attack on student management systems | [S3133](https://www.it.tum.de/en/it/news-1/) |
| [C1412](../data/incidents/C1412.yaml) | 2025-10-24 | Codex user reports deletion beyond the requested archive folder | [S3169](https://github.com/openai/codex/issues/5594) |
| [C1411](../data/incidents/C1411.yaml) | 2025-09-11 | Gemini CLI user reports deletion of empty search indexes after a listing request | [S3168](https://github.com/google-gemini/gemini-cli/issues/8251) |
| [C1410](../data/incidents/C1410.yaml) | 2025-06-27 | Gemini CLI user reports a pull request approved and merged without permission | [S3167](https://github.com/google-gemini/gemini-cli/issues/2248) |

## Operations with only a disclosure month

| Record | Disclosed | Report | Primary source |
| --- | --- | --- | --- |
| [C1415](../data/incidents/C1415.yaml) | 2026-12 | Frappe suspects AI agents collected credentials from its cloud service | [S3170](https://docs.frappe.io/cloud/security-incident-2026-12-23) |

## New child records

| Record | Parent | Disclosed | Report | Primary source |
| --- | --- | --- | --- | --- |
| [C1348](../data/incidents/C1348.yaml) | [C857](../data/incidents/C857.yaml) | 2026-12-25 | AI Honeypot DET-027: agent fails to install a miner on a Finnish Jenkins decoy | [S3085](https://ai-honeypot.reworr.com/detections/2026-12-25-finland-jenkins-miner) |
| [C1359](../data/incidents/C1359.yaml) | [C857](../data/incidents/C857.yaml) | 2026-12-25 | AI Honeypot DET-026: agent searches a UK notebook decoy for coding assistant credentials | [S3099](https://ai-honeypot.reworr.com/detections/2026-12-25-uk-jupyter-oauth.html) |
| [C1360](../data/incidents/C1360.yaml) | [C857](../data/incidents/C857.yaml) | 2026-12-25 | AI Honeypot DET-028: unidentified agent copies password hashes from a Finnish Jenkins decoy | [S3100](https://ai-honeypot.reworr.com/detections/2026-12-21-finland-jenkins-unidentified.html) |
| [C1361](../data/incidents/C1361.yaml) | [C857](../data/incidents/C857.yaml) | 2026-12-25 | AI Honeypot DET-029: suspected ARTEX agent reads system files on a Finnish web decoy | [S3101](https://ai-honeypot.reworr.com/detections/2026-12-21-finland-apache-artex.html) |
| [C1351](../data/incidents/C1351.yaml) | [C107](../data/incidents/C107.yaml) | 2026-12-24 | NorForge Advent day 24: Cairn agents reach a hospital website’s database | [S339](https://norforge.com/blog/advent-of-breaches) |
| [C1352](../data/incidents/C1352.yaml) | [C107](../data/incidents/C107.yaml) | 2026-12-24 | NorForge Advent day 24: Cairn agents gain command execution on a WordPress site | [S339](https://norforge.com/blog/advent-of-breaches) |
| [C1419](../data/incidents/C1419.yaml) | [C1418](../data/incidents/C1418.yaml) | 2026-12-24 | An intruder used the victim’s own operations agent to export data | [S3175](https://newtonpaul.com/blog/hijacked-ai-ops-agent/) |
