# Library

Generated from [`sources.jsonl`](sources.jsonl) by `nomos library build`. Do not edit by hand.

Sources: 131 — read 4, partial 116, unread 10, rejected 1.

| category | sources |
|---|---|
| adopted | 19 |
| planned | 29 |
| framing | 75 |
| declined | 1 |
| pending | 7 |

Queue: 7 pending (cap 5, **over cap**).

## Adopted

| source | mechanism | where |
|---|---|---|
| [abc-benchmarks](https://arxiv.org/abs/2507.02825) | audit, false_completion, negative_controls | src/nomos/audit.py, tests/test_audit.py |
| [ai-agents-that-matter](https://arxiv.org/abs/2407.01502) | pass_pow_k | src/nomos/audit.py |
| [akn-naming](https://docs.oasis-open.org/legaldocml/akn-nc/v1.0/akn-nc-v1.0.pdf) | work_identity | src/nomos/model.py |
| [alchourron-bulygin-1971](https://ia802905.us.archive.org/21/items/in.ernet.dli.2015.139562/2015.139562.Normative-Systems.pdf) | uc_coverage | src/nomos/coverage.py |
| [contractnli](https://aclanthology.org/2021.findings-emnlp.164.pdf) | claim_verdicts | src/nomos/claims.py |
| [coupette-law-smells](https://doi.org/10.1007/s10506-022-09329-1) | orphan_term_smell | src/nomos/store.py |
| [demartim-diachronic](https://arxiv.org/abs/2506.07853) | edition_chain | src/nomos/store.py, src/nomos/asof.py |
| [eli](https://eur-lex.europa.eu/eli-register/what_is_eli.html) | external_identifier | src/nomos/provenance.py |
| [hohfeld-1913](https://dn721907.ca.archive.org/0/items/hohfeld-1913-some-fundamental-legal-conceptions-as-applied-in-j/Hohfeld%20-%201913%20-%20Some%20Fundamental%20Legal%20Conceptions%20as%20Applied%20in%20J.pdf) | hohfeld_atoms | src/nomos/model.py |
| [horner-ddl-llm](https://arxiv.org/abs/2506.08899) | structured_extraction_eval | src/nomos/extract.py |
| [ig2-codebook](https://newinstitutionalgrammar.org/resources/IG%202.0%20Codebook%20v1.4.pdf) | execution_constraints | src/nomos/model.py |
| [large-legal-fictions](https://arxiv.org/abs/2401.01301) | anchor_or_refuse | src/nomos/anchors.py |
| [legalruleml-core](https://docs.oasis-open.org/legalruleml/legalruleml-core-spec/v1.0/os/legalruleml-core-spec-v1.0-os.html) | permission_strength | src/nomos/model.py, src/nomos/compat.py |
| [markovich-2019](https://orbilu.uni.lu/bitstream/10993/41665/1/Markovich2019_Article_UnderstandingHohfeldAndFormali.pdf) | cell_counterparty | src/nomos/cells.py |
| [nist-ir-8477](https://nvlpubs.nist.gov/nistpubs/ir/2024/NIST.IR.8477.pdf) | cell_relations | src/nomos/cells.py |
| [parajudica](https://arxiv.org/abs/2512.05453) | coexistence | src/nomos/coexist.py |
| [prior-temporal-qa](https://arxiv.org/abs/2605.23497) | as_of_applicability | src/nomos/asof.py |
| [prov-o](https://www.w3.org/TR/prov-o) | provenance_graph | src/nomos/provenance.py |
| [tau-bench](https://arxiv.org/abs/2406.12045) | pass_pow_k | src/nomos/audit.py |

## Queue

| # | source | relevance | status | next action |
|---|---|---|---|---|
| 1 | sergot-normative-positions | core | partial | finish reading and decide adopt / not adopt |
| 2 | annotares-2026 | core | unread | read the full text and record a read_note |
| 3 | hart-open-texture-1961 | core | unread | read the full text and record a read_note |
| 4 | sieckmann-competences-2023 | core | unread | read the full text and record a read_note |
| 5 | dellarocas-2003 | useful | partial | finish reading and decide adopt / not adopt |
| 6 | douceur-sybil | useful | partial | finish reading and decide adopt / not adopt |
| 7 | deo-smt-2026 | useful | unread | read the full text and record a read_note |

## Questions

| question | sources | by decision | by kind |
|---|---|---|---|
| M-A | 3 | noted 3 | doctrine 3 |
| M-A2 | 2 | noted 2 | critique 1, data 1 |
| M-B | 1 | noted 1 | mechanism 1 |
| M-C | 3 | noted 3 | data 1, mechanism 2 |
| M-C2 | 5 | noted 2, planned 3 | mechanism 5 |
| M-D | 1 | noted 1 | data 1 |
| M-D2 | 2 | noted 2 | data 1, mechanism 1 |
| M-E | 1 | noted 1 | doctrine 1 |
| M-E2 | 5 | noted 4, planned 1 | data 5 |
| M-F | 2 | noted 2 | critique 1, doctrine 1 |
| M-F2 | 3 | noted 1, planned 2 | data 3 |
| M-G2 | 2 | noted 2 | data 1, mechanism 1 |
| M-H2 | 3 | noted 2, planned 1 | data 3 |
| Q-A | 3 | noted 2, planned 1 | data 2, doctrine 1 |
| Q-B | 2 | planned 2 | doctrine 1, mechanism 1 |
| Q-C | 3 | noted 3 | mechanism 3 |
| Q-D | 3 | noted 3 | mechanism 3 |
| Q-E | 3 | noted 2, planned 1 | mechanism 3 |
| Q-F | 1 | planned 1 | mechanism 1 |
| Q-G | 2 | noted 2 | data 2 |
| Q-H | 2 | noted 2 | mechanism 2 |
| Q11 | 1 | noted 1 | critique 1 |
| Q12 | 1 | pending 1 | mechanism 1 |
| Q13 | 3 | noted 2, planned 1 | data 3 |
| Q2 | 5 | noted 3, planned 2 | doctrine 4, mechanism 1 |
| Q3 | 4 | noted 1, pending 1, planned 2 | doctrine 1, mechanism 3 |
| Q4 | 3 | noted 2, pending 1 | doctrine 3 |
| Q5 | 2 | noted 2 | mechanism 2 |
| Q6 | 1 | pending 1 | data 1 |
| Q8 | 1 | planned 1 | doctrine 1 |

## Core

| source | year | status | claim |
|---|---|---|---|
| [abc-benchmarks](https://arxiv.org/abs/2507.02825) | 2025 | read | Of ten popular agent benchmarks, seven have outcome-validity flaws, seven task-validity issues, and all reporting limitations. |
| [abramitzky-kibbutz-entry-price](https://ranabr.people.stanford.edu/sites/g/files/sbiybj26066/files/media/file/abramitzky_qje_2008.pdf) | 2008 | partial | Property handed over on joining 'cannot be recovered upon exit' — the cost of leaving was paid at the door, and the exit cell must carry what is left behind. |
| [activitypub-follow-accept-undo](https://www.w3.org/TR/activitypub/) | 2018 | partial | Follow, Accept/Reject, Block and Undo are four separate relations between two named actors: one proposes a link, the other accepts or refuses it, either may refuse interaction, and either may withdraw its own act. |
| [ai-agents-that-matter](https://arxiv.org/abs/2407.01502) | 2024 | read | Agent evaluation focuses on accuracy without cost, producing needlessly complex systems and mistaken conclusions about gains. |
| [akn-naming](https://docs.oasis-open.org/legaldocml/akn-nc/v1.0/akn-nc-v1.0.pdf) | 2019 | partial | Separates Work-level identity (wId, stable across renumbering) from Expression-level identity (eId, changes with the edition). |
| [alchourron-bulygin-1971](https://ia802905.us.archive.org/21/items/in.ernet.dli.2015.139562/2015.139562.Normative-Systems.pdf) | 1971 | partial | Completeness and independence are relative to a declared Universe of Cases and Universe of Solutions: a set is complete when every case has a solution, and independent when no norm can be removed without changing the result. |
| [alchourron-bulygin-expressive](https://link.springer.com/content/pdf/10.1007/978-94-007-0848-8.pdf) | 1981 | partial | The expressive conception analyses norms as normative acts; separating a prohibition from its punitive reinforcement is a defensible modelling distinction, but the source does not establish our standalone-cell architecture or a minimal basis of prohibition, permission and obligation. |
| [ambrus-group-vs-individual](https://public.econ.duke.edu/~aa231/groups09revised.pdf) | 2009 | partial | Without deliberation a group's choice equals the median member's choice; with deliberation the neighbouring position also gains influence — so a group is not a person with a different name, it is a person plus a procedure. |
| [andreoni-petrie-action-and-identity](https://econweb.ucsd.edu/~jandreon/Publications/JPubE2004.pdf) | 2004 | partial | Revealing what each person gave, or revealing who they are, each alone has no significant effect; together they raise giving by 59%. |
| [annotares-2026](https://arxiv.org/abs/2608.03898) | 2026 | unread | Annotates condition (Tatbestand) and consequence (Rechtsfolge) spans in German statutes, with rule-based, CRF, BiLSTM and LLM baselines. |
| [beanstalk-dao](https://en.wikipedia.org/wiki/Beanstalk_Farms_flash_loan_attack) | 2022 | partial | Beanstalk failed although a 24-hour proposal age and an emergency execution path already existed: flash-loan-supplied voting power passed the threshold in one transaction. The failure was a missing anti-flash-loan measure, not a missing delay. |
| [berkowitz-2003](https://doi.org/10.1016/S0014-2921(01)00196-9) | 2003 | partial | How law was transplanted and received matters more than the legal family; adaptation correlates with legality. |
| [brown-cahn-carbone-price-of-exit](https://wustllawreview.org/wp-content/uploads/2022/08/The-Price-of-Exit.pdf) | 2022 | partial | Leaving a couple is not one act: assets are disentangled, one party leaves the home, and involvement with children continues — three relations end or survive differently. |
| [catala](https://arxiv.org/abs/2103.03198) | 2021 | partial | Statutes that are algorithms can be translated into a default-logic language with a proved compiler; a formalisation found a bug in the official implementation. |
| [corrado-transparency-bribery](https://www.nature.com/articles/s41598-025-05011-2) | 2025 | partial | Making a bribe attempt visible to the group, with no monetary consequence and a computerised bureaucrat, reduced bribe attempts — the closest thing to 'publicity alone changed behaviour' in the batch. |
| [de-bgb-705](https://www.gesetze-im-internet.de/bgb/__705.html) | 2024 | read | A cooperation is created by a contract of named members and may be capable or incapable of acquiring rights itself — the fork the model must state, not a guarantee of no external capacity. |
| [de-feuerwehrbeitrag-zweckgebunden](https://www.einsiedeln.ch) | None | partial | A levy whose revenue may be used only for fire protection, with the amount set by a formula — an explicit tax-to-service link. |
| [debian-mozilla-branding-overlap](https://lwn.net/Articles/676963/) | 2016 | partial | Two closures over the same object were reconciled by a conditional permission — branding may be used if the patches fall in a named category — not by unifying the rules. |
| [demartim-diachronic](https://arxiv.org/abs/2506.07853) | 2025 | unread | Akoma Ntoso and FRBR lack a formal pattern for versioning individual components; temporal and language versions per component are proposed. |
| [eu-261-2004-art-7](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32004R0261) | 2004 | partial | A guarantee in the strict sense: a defined outcome with a fixed remedy (EUR 250/400/600) when it fails, distinct from the transport service itself. |
| [eur-lex-cellar](https://eur-lex.europa.eu/content/help/data-reuse/reuse-contents-eurlex-details.html) | 2024 | partial | ELI identifiers, Formex XML and an RDF model with validity intervals; reuse conditions differ from the source acts. |
| [fr-societe-en-participation](https://www.juritravail.com/Actualite/la-societe-en-participation-sep-sous-tous-ses-aspects-juridiques/Id/378397) | 2025 | partial | A form with no legal personality whose contracts are concluded by its members — the cooperation model in its purest documented form. |
| [fr-taxes-affectees-2024](https://www.ccomptes.fr) | 2024 | partial | The link between a tax and a service is a condition of admissibility for assigning the tax to a third party, not a description — the strongest form of the link found. |
| [frey-governing-online-goods](https://arxiv.org/abs/2202.01317) | 2022 | partial | Across ~80 000 online communities, 83.5% of institutional statements are norms stated without a consequence, and a 'requirement' is a norm plus an explicit 'or else' — the empirical form of our rule that a consequence is a separate cell. |
| [gruninger-fox-1994](https://eil.mie.utoronto.ca/wp-content/uploads/enterprise-modelling/papers/gruninger-onto-ecai94.pdf) | 1994 | partial | Competency questions are the benchmark of an ontology: it is sufficient when it answers 'all and only the correct solutions' to independent questions, not when it looks complete from inside. |
| [hague-principles-2015](https://www.hcch.net/en/instruments/conventions/specialised-sections/choice-of-law) | 2015 | partial | The forum decides when to give effect to mandatory rules and public policy of another state; the point of application is the forum, not an abstract stack. |
| [hart-open-texture-1961](https://doi.org/10.1093/acprof:oso/9780199641704.001.0001) | 1961 | unread | General terms have a core of settled meaning and a penumbra; the penumbra is resolved by decision, not by definition. |
| [hellner-ordre-public](https://portal.ejtn.eu/Documents/HELLNER_Ordre%20public%20and%20mandatory%20rules.pdf) | 2000 | partial | Mandatory rules have a direct scope of application; public policy operates as a limit on the application of foreign law. |
| [hirschman-exit-voice](https://www.hup.harvard.edu/books/9780674276604) | 1970 | partial | Hirschman analyses exit and voice as interacting responses to decline, with loyalty conditioning their use; exit's corrective effect is conditional, and no dependence on reputation is established. |
| [hohfeld-1913](https://dn721907.ca.archive.org/0/items/hohfeld-1913-some-fundamental-legal-conceptions-as-applied-in-j/Hohfeld%20-%201913%20-%20Some%20Fundamental%20Legal%20Conceptions%20as%20Applied%20in%20J.pdf) | 1913 | partial | Eight jural relations in correlative and opposite pairs; rights are relations between persons, not things. |
| [horner-ddl-llm](https://arxiv.org/abs/2506.08899) | 2025 | partial | A pipeline segments text, extracts deontic rules and measures logical correctness; extraction is the main error source. |
| [ietf-rfc7282-rough-consensus](https://www.rfc-editor.org/rfc/rfc7282.html) | 2014 | partial | A group decision is a relation between an objector, the group and a chair: the objection must be addressed, not necessarily accommodated, and '51% of the working group does not qualify as rough consensus'. |
| [ig2-codebook](https://newinstitutionalgrammar.org/resources/IG%202.0%20Codebook%20v1.4.pdf) | 2024 | partial | Splits activation conditions (what triggers a rule) from execution constraints (temporal, spatial, procedural qualifiers); separates constitutive from regulative statements. |
| [ilo-forced-labour-indicators](https://www.ilo.org/sites/default/files/wcmsp5/groups/public/@ed_norm/@declaration/documents/publication/wcms_203832.pdf) | 2012 | partial | A right to leave that cannot be exercised is not an exit: retained documents, withheld wages and debt bind a person to a relation they formally may end. |
| [kanger-lindahl-26](https://www.doc.ic.ac.uk/~mjs/publications/NormPos_Handbook.pdf) | 1977 | partial | Kanger's analysis gives 6 one-agent and 26 two-agent atomic types; Lindahl's gives 7 and 35 (127 in a finer reading); Sergot reports that 255 relationships can be generated refining these — exhaustive relative to a declared logic, and refinable without limit. |
| [kaplow-rules-standards-1992](https://scholarship.law.duke.edu/dlj/vol42/iss3/2/) | 1992 | partial | Rules fix content ex ante; standards defer it to application, so the cost shifts from drafting to interpretation and proof. |
| [large-legal-fictions](https://arxiv.org/abs/2401.01301) | 2024 | partial | Legal hallucinations are prevalent (58–88% on verifiable questions about random federal cases); self-contradiction gives a lower bound. |
| [legalruleml-core](https://docs.oasis-open.org/legalruleml/legalruleml-core-spec/v1.0/os/legalruleml-core-spec-v1.0-os.html) | 2021 | partial | Distinguishes strong permission (explicitly granted, can derogate a prohibition) from weak permission (absence of a prohibition); models penalties as suborder lists. |
| [legislation-gov-uk-api](https://www.legislation.gov.uk/openapi) | 2024 | partial | Point-in-time versions, amendment tracking and stable identifiers via an open API under OGL v3.0. |
| [legrand-1997](https://www.pierre-legrand.com/transplants.pdf) | 1997 | partial | Meaning does not travel with the rule; the receiving legal culture redefines it, so a transplanted text is not the same rule. |
| [lewis-mbendjele-egalitarian](https://discovery.ucl.ac.uk/id/eprint/10177706/1/Lewis%202014%20Egalitarian%20chapter%20(preprint).pdf) | 2014 | partial | Two relations readable without an enforcer: a household member consumes freely what enters the household, and someone who disagrees with a collective proposal simply goes elsewhere the next day, without remonstration. |
| [markovich-2019](https://orbilu.uni.lu/bitstream/10993/41665/1/Markovich2019_Article_UnderstandingHohfeldAndFormali.pdf) | 2019 | partial | A Hohfeldian position is not definable without the second party: directionality is part of the relation, not metadata. |
| [network-commons-license](https://github.com/MassMesh/governance/blob/main/ncl.md) | None | partial | Four relations — use for any purpose that does not constrain others, know how the network works, offer and accept services on one's own terms, join and extend the same rights — plus withdrawal of accession as exit. |
| [nist-ir-8477](https://nvlpubs.nist.gov/nistpubs/ir/2024/NIST.IR.8477.pdf) | 2024 | partial | A mapping between two concepts needs a relationship type (subset, intersects, equal, superset, no relationship) and a rationale (syntactic, semantic, functional); the two must be stated together. |
| [node-iojs-fork](https://lwn.net/Articles/628527/) | 2015 | partial | The split was not about being heard: an advisory board gave developers a voice but 'no formal leadership or governance role'. The repair named the missing relation explicitly — 'decision making autonomy from the foundation and its board'. |
| [oecd-cracking-code](https://www.oecd.org/en/publications/cracking-the-code_3afe6ba5-en.html) | 2020 | partial | Rules as Code is an official machine-consumable representation; it does not remove interpretation, it makes it visible. |
| [ostrom-2010](https://web.pdx.edu/~nwallace/EHP/OstromPolyGov.pdf) | 2010 | partial | Many formally independent decision centres can form a coherent system through competition, contracts and conflict resolution; nested layers, monitoring and graduated sanctions matter. |
| [ostrom-design-principles](https://en.wikipedia.org/wiki/Governing_the_Commons) | 1990 | partial | Ostrom identifies eight recurring design principles associated with robust commons institutions; she explicitly declines to call them necessary conditions, and two of them (graduated sanctions, conflict resolution) are coercion under our rule. |
| [pabulib-published-ballots](https://github.com/pabulib/pabulib_process_data) | 2026 | partial | A city publishes official results and anonymised ballots side by side, and a divergence must stay visible rather than be silently replaced — verifiability without secrecy. |
| [parajudica](https://arxiv.org/abs/2512.05453) | 2025 | unread | Two internally consistent frameworks (e.g. HIPAA and GDPR) can coexist without a shared arbiter; results are locally monotone, globally non-monotone. |
| [parnas-1972](https://www.cse.sc.edu/~mgv/csce590f20/ParnasCriteria.pdf) | 1972 | partial | A module is a responsibility assignment that hides a design decision likely to change — not a step in the processing and not the smallest unit. |
| [pico-peering-agreement](https://picopeer.net/) | None | partial | Five clauses between node owners: free transit, publish what is needed to peer, no warranty, a local acceptable-use policy that may not contradict the first three, local amendments — and the service may be withdrawn at any time with no notice. |
| [prakken-burden-2001](https://webspace.science.uu.nl/~prakk101/pubs/burden.pdf) | 2001 | partial | Burden of proof determines which counterarguments are required and when the burden shifts; a truth-valued condition cannot capture that. |
| [promann-observability-no-effect](https://ediss.sub.uni-hamburg.de/bitstream/ediss/11077/1/Dissertation_Promann_Ver%C3%B6ffentlichung_mit_Anhang.pdf) | 2024 | partial | In one experiment, being observed by a reference group had no detectable effect on honesty — while information about what others did did affect decisions. |
| [rome-i-mandatory-ordre-public](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32008R0593) | 2008 | partial | Two different operations: an overriding mandatory rule replaces the otherwise applicable law, while ordre public only blocks the result that is manifestly incompatible with the forum. |
| [ru-agidel-guaranteed-services](https://bashkor-gov.ru/doc/71385) | 2013 | partial | A municipal act that lists the services guaranteed free to the consumer, with the recipient and a zero price per row — the shape an enumerated minimum needs. |
| [ru-voter-registration-residence](https://sudact.ru) | 2026 | partial | Residence for local voting is established by the fact of a registered place of residence — a checkable criterion for a voter list. |
| [sacco-1991](https://www.dsps.unict.it/sites/default/files/files/Sacco,Legal%20Formants.pdf) | 1991 | partial | A legal system is made of formants (statutes, case law, doctrine) that can diverge; words do not have permanent meanings, so textual identity is not functional identity. |
| [sartor-formal-model-argumentation-1994](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1467-9337.1994.tb00175.x) | 1994 | partial | Applicability and preference are argued, not read off a rank; competence is one of the grounds that can be attacked. |
| [scc-2021-914](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF?uri=CELEX%3A32021D0914) | 2021 | partial | The clauses may be adapted only by selecting a module and filling the appendix; changing the roles of the parties changes the module, not a parameter. |
| [sergot-normative-positions](https://www.doc.ic.ac.uk/~mjs/publications/NormPos_Handbook.pdf) | 2012 | partial | Kanger–Lindahl style analysis yields a partition of all normative positions between two agents for one action type — more fine-grained than our eight Hohfeld relations. |
| [sieckmann-competences-2023](https://cris.fau.de/publications/332590911/) | 2023 | unread | Competence is not permission: exercising it changes normative status, and its absence makes the act invalid rather than merely wrongful. |
| [smith-modularity](https://dash.harvard.edu/bitstreams/7312037c-a55b-6bd4-e053-0100007fdf3b/download) | 2006 | partial | Modules work through information hiding and standard interfaces; cross-references defeat modularity and create traps. |
| [solid-web-access-control](https://solidproject.org/TR/wac) | 2024 | partial | Read, Append, Write and Control are four separate permissions on a resource, and Control over the access list is explicitly not read access to the resource — the right to decide who may read is a different relation from the right to read. |
| [ssb-subjective-replication](https://conferences.sigcomm.org/acm-icn/2019/proceedings/icn19-19.pdf) | 2019 | partial | Interest in replicating a feed is expressed locally by the receiving peer, and a block limits transitive replication — so 'available to the group' and 'seen by the group' are different states. |
| [tau-bench](https://arxiv.org/abs/2406.12045) | 2024 | partial | Defines pass^k (all k trials succeed) against pass@k (at least one), and reports a steep drop from pass^1 to pass^8. |
| [tiebout-1956](https://courses.cit.cornell.edu/econ4260/out%20combined/Tiebout-PureTheoryLocal-1956.pdf) | 1956 | partial | Jurisdictional choice through mobility yields a market-like allocation under strong assumptions of knowledge, mobility and no externalities. |
| [uk-nhs-18-week-standard](https://publications.parliament.uk/pa/cm5901/cmselect/cmpubacc/820/report.html) | 2025 | partial | A declared standard (92% within 18 weeks) met for 59% of pathways — the measured gap between an enumerated guarantee and delivery. |
| [us-mn-clt-462a-31](https://www.revisor.mn.gov/statutes/cite/462A.31) | 2023 | read | A ground lease of up to 99 years with affordability, first-option and sublease limits — a real term-and-revocation construction, held by a non-profit rather than a person. |
| [van-berkel-conflict-of-laws-2023](https://orbilu.uni.lu/handle/10993/60880) | 2023 | partial | Applicability is an argument about which normative system governs, decided before priority between norms; renvoi and forum shopping are part of that argument. |
| [waddington-silences-2019](https://www.oecd.org/content/dam/oecd/en/publications/reports/2020/10/dechiffrer-le-code_d56cab77/3afe6ba5-en.pdf) | 2019 | partial | Encoding a rule forces choices the text leaves open ('four and a half' means what, exactly); the choice is a distribution of power, not a technical detail. |

## Useful

| source | year | status | claim |
|---|---|---|---|
| [barron-rissanen-yu-1998](https://web.mit.edu/6.433/www/handouts/minimumdescriptionlength.pdf) | 1998 | partial | MDL compares models by description length including the cost of the model class, not by the number of elements. |
| [batory-2005](https://www.cs.utexas.edu/ftp/predator/splc05.pdf) | 2005 | partial | A configuration is valid when a propositional formula over feature selections is satisfied; a model can be wrong without containing a contradiction. |
| [blawx](https://ceur-ws.org/Vol-3193/paper4GDE.pdf) | 2022 | partial | Block-based encoding with s(CASP) gives non-programmers defaults, exceptions and explanations. |
| [care-principles](https://www.gida-global.org/care) | 2019 | partial | Collective benefit, authority to control, responsibility and ethics: data about a community is governed with that community, not only about it. |
| [catala-book](https://book.catala-lang.org/) | 2024 | partial | Documents the lawyer-programmer workflow, the explicit link between text and code, and the limits of useful formalisation. |
| [ch-baurecht-zgb](https://www.fedlex.admin.ch) | None | partial | A time-limited, transferable right to build on land that returns to the owner on expiry — the term-and-return shape without the person-only rule. |
| [ch-evoting-ordinance-2022](https://www.fedlex.admin.ch/eli/cc/2022/336/en) | 2022 | partial | Verifiability through published proofs and decryption protocols — a model of auditability, but with a secret ballot. |
| [chvatal-1979](https://people.stfx.ca/tjsmith/lec/W23CSCI435/Chv79.pdf) | 1979 | partial | Minimum set cover is NP-hard; greedy gives an H(d) approximation, so any 'minimal catalogue' claim must state the covered set and the method. |
| [constitute-project](https://comparativeconstitutions.org) | 2024 | unread | An OWL ontology of constitutional topics plus the text of constitutions in force, aimed at drafters choosing among options. |
| [contractnli](https://aclanthology.org/2021.findings-emnlp.164.pdf) | 2021 | partial | Classifies hypotheses as entailed, contradicted or not mentioned, with evidence spans. |
| [coupette-law-smells](https://doi.org/10.1007/s10506-022-09329-1) | 2023 | unread | A taxonomy of drafting smells (duplicate phrases, long elements, large reference trees, ambiguous syntax) with text and graph methods. |
| [dapreco](https://doi.org/10.1016/j.ipm.2019.102091) | 2020 | unread | A worked example of aligning two normative documents with Reified I/O logic and distinguishing formal from substantive correspondence. |
| [de-daseinsvorsorge-catalog-2025](https://link.springer.com/content/pdf/10.1007/s41358-025-00433-w.pdf) | 2025 | partial | Germany has a subject catalogue of municipal services (water, waste water, education, gas, finance) but no single act enumerating what every resident gets free. |
| [defeasibility-argumentation-2020](https://link.springer.com/article/10.1007/s10503-020-09544-w) | 2020 | partial | Defeasibility is the absence of sufficiently strong reasons against applying a rule, not the falsity of its condition. |
| [dellarocas-2003](https://doi.org/10.1287/mnsc.49.10.1407.17308) | 2003 | partial | Online feedback mechanisms build trust but are gameable; design, evaluation and use are distinct problems. |
| [deo-smt-2026](https://arxiv.org/abs/2602.00000) | 2026 | unread | Encodes several deontic logics in SMT and returns countermodels, which is what a conflict claim needs to be falsifiable. |
| [douceur-sybil](https://www.microsoft.com/en-us/research/wp-content/uploads/2002/01/IPTPS2002.pdf) | 2002 | partial | Without a trusted identity authority, one entity can present many identities; the vote count is not a measure of independent opinion. |
| [eli](https://eur-lex.europa.eu/eli-register/what_is_eli.html) | 2019 | partial | HTTP URIs plus metadata for legislation, including article-level identifiers and point-in-time versions. |
| [es-catalan-ombudsman-waiting](https://www.sindic.cat) | 2011 | partial | A guarantee without an organisational remedy fails: patients wait beyond the maximum term and are not told of their right to be redirected. |
| [eu-pillar-social-rights-2017](https://op.europa.eu/webpub/empl/european-pillar-of-social-rights/en/) | 2017 | partial | Twenty numbered principles, including access to essential services — enumerated but conditional, which is the distinction the minimum must not blur. |
| [fiske-relational-models](https://psycnet.apa.org/record/1992-25339-000) | 1992 | partial | Fiske proposes four elementary models that organise a wide range of social relations, supported by ethnographic work and 19 experiments in 5 cultures; the paper does not establish their unrestricted mathematical minimality. |
| [gomes-demand-sharing-right](https://press-files.anu.edu.au/downloads/press/p111611/pdf/ch104.pdf) | None | partial | Recipients treat what they are given as a right, and selfishness is answered with ridicule and malicious gossip — the exchange is not a voluntary transfer but a claim with a social consequence. |
| [governatori-abrogation](https://deon2008.uni.lu/Governatori.pdf) | 2008 | partial | Abrogation and annulment differ in their effect on past facts: abrogation stops the norm, annulment can require restoring the prior state. |
| [governatori-asp-ddl](https://link.springer.com/article/10.1007/s13218-024-00854-9) | 2024 | partial | DDL can be computed by an ASP meta-program; a naive ASP encoding gives wrong results on conflicting rules without a superiority relation. |
| [govinfo-bulk](https://www.govinfo.gov/bulkdata/xml) | 2024 | partial | Bulk XML for bills, the Federal Register and CFR; coverage of historical periods depends on the collection. |
| [greif-maghribi-debate](https://www.cesifo.org/DocDL/cesifo1_wp2254.pdf) | 2008 | partial | Whether reputation worked without an enforcer is disputed: Greif says yes, Edwards and Ogilvie say the traders used formal law, Bernstein notes a sampling bias in the surviving letters. |
| [guifi-compensation-tables](https://landing.guifi.net/wp-content/uploads/2024/01/ACM-SIGCOMM-2016-Baig-et-al.-Making-Community-Networks-Economically-Sustainable.-The-Guifi.net-Experience-2.pdf) | 2016 | partial | Competing operators share one infrastructure through compensation tables and a contract with the foundation — overlap managed by a standing procedure, and by money. |
| [haapio-hagan-2016](https://law.stanford.edu/wp-content/uploads/2017/08/SSRN-id2747280.pdf) | 2016 | partial | Patterns are suggestions, not requirements, and need maintenance: libraries fail when they are too formal, static or detached from practice. |
| [hafiz-privacy-patterns-2006](https://hillside.net/plop/2006/Papers/ACMConferenceProceedings/Sleeping_in_Public/a7-hafiz.pdf) | 2006 | partial | A privacy pattern records problem, forces, consequences and related patterns — including its own failure mode (the anonymising proxy is a single point of failure). |
| [hess-molt-atomic-sets-2025](https://arxiv.org/pdf/2501.12490) | 2025 | partial | An atomic set is a group of features that always take the same value in every valid configuration; it can be condensed, but sameness of selection is not sameness of meaning. |
| [hoenow-identity-disclosure](https://pmc.ncbi.nlm.nih.gov/articles/PMC12644118) | 2025 | partial | Revealing who is in the group, while keeping individual contributions private, lowered contributions — the opposite direction from the visibility effects above. |
| [jp-rights-no-personality-association](https://www.courts.go.jp/app/files/hanrei_jp/694/053694_hanrei.pdf) | None | partial | An association without personality can acquire rights through a representative, with property held collectively by the members. |
| [katz-bommarito-2014](https://rd.springer.com/content/pdf/10.1007/s10506-014-9160-8.pdf) | 2014 | partial | Legal complexity can be measured on structure, interdependence and language, but the linguistic measure does not capture semantics. |
| [kraut-resnick-online](https://mitpress.mit.edu/9780262016575/building-successful-online-communities/) | 2012 | partial | Kraut and Resnick synthesise evidence-based approaches to online community design — moderation, throttling, reputation, graduated sanctions, identity continuity; they do not establish a minimal four-relation structure that dispenses with enforcement. |
| [l4](https://l4-documentation.readthedocs.io/en/latest/docs/returning-L4-and-law.html) | 2023 | partial | Treats contracts and legislation as specifications of state transitions; ambiguity becomes a compile-time warning. |
| [legalbench](https://arxiv.org/abs/2308.11462) | 2023 | partial | 162 tasks over six kinds of legal reasoning; a benchmark for models, not for module composition. |
| [lkif-core](https://ceur-ws.org/Vol-321/paper3.pdf) | 2007 | partial | Norms qualify situations as obliged, allowed or disallowed; definitions and deontic statements are different statement kinds. |
| [makinson-torre-io](https://icr.uni.lu/leonvandertorp/papers/jpl00.pdf) | 2000 | partial | Conditional norms are input/output operations, not reversible implications; inputs are not generally outputs. |
| [nist-sp-800-53a](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53Ar5.pdf) | 2022 | partial | Coverage is not presence: an assessment has depth and coverage attributes, and a control is judged by determination statements with evidence, not by its title. |
| [openfisca](https://openfisca.org) | 2011 | partial | Modular, API-served microsimulation of tax-benefit rules; used to compare reforms ex ante. |
| [openfisca-architecture](https://openfisca.org/doc/architecture.html) | 2024 | partial | Separates a computation core from jurisdiction packages, with parameters, entities and extensions. |
| [oscal-mapping-v1-2-1](https://pages.nist.gov/OSCAL-Reference/models/v1.2.1/mapping/json-reference/) | 2024 | partial | A mapping is stored at statement level with relationship, matching-rationale and coverage; confidence is not calibrated probability. |
| [pace-schapachnik](https://ebooks.iospress.nl/volumearticle/7617) | 2012 | partial | Claim, freedom, power and immunity are reducible to permissions and obligations over actions — a reduction result that would shrink the vocabulary. |
| [pereda-group-size](https://link.springer.com/article/10.1038/s41598-019-41988-3) | 2019 | partial | The same subject playing groups of 5 to 40 shows cooperation rising with group size — the opposite direction from the meta-analytic result in the same batch. |
| [prior-temporal-qa](https://arxiv.org/abs/2605.23497) | 2026 | partial | Models apply superseded rules and prefer newer provisions; filtering retrieval by the fact date is the strongest mitigation. |
| [pronto](https://doi.org/10.1007/978-3-319-98349-6_6) | 2018 | unread | GDPR modelled with deontic operators and LegalRuleML, including temporal change of the document. |
| [prov-o](https://www.w3.org/TR/prov-o) | 2013 | partial | Entity, Activity, Agent with used/generated/attributed relations describe who produced what, when and from what. |
| [python-pep13-governance](https://peps.python.org/pep-0013/) | 2018 | partial | A leader stepping down, an elected council and a term limit are three separate relations; the community replaced one with the others without collapsing. |
| [reinders-folmer-representatives-noise](https://repub.eur.nl/pub/101341/GPIR-16-175_R2_Subm_19_5_17.pdf) | 2019 | partial | The same reciprocity relation breaks differently when a representative acts for a group: noise destroys cooperation between representatives but not between individuals. |
| [ross-directives-norms-1968](https://jura.ku.dk/jurabog/pdf/juridiske-monografier/ross_directives_and_norms_1968.pdf) | 1968 | partial | Competence norms and ultra vires acts: invalidity is a different consequence from a breach of duty. |
| [ru-zhk-46-voting-protocol](https://www.uloblsud.ru) | 2023 | partial | A housing association vote is recorded in a protocol with a participant list and can be challenged in court — openness through record and challenge, not through secrecy. |
| [sara](https://arxiv.org/abs/2005.05257) | 2020 | partial | A statute plus a case is an entailment task; a Prolog solver reaches 100% on the constructed cases. |
| [sartor-2006](https://deon2008.uni.lu/Sartor_Paper.pdf) | 2006 | partial | A power is a normative conditional: an action produces a legal effect under conditions; liability is the passive side. |
| [sartor-2008-agents](http://deon2008.uni.lu/Sartor.pdf) | 2008 | partial | Normative concepts compose from simple elements: action, deontic operator, condition, power to change normative positions. |
| [smith-property-2012](https://harvardlawreview.org/wp-content/uploads/2012/05/vol125_h.smith.pdf) | 2012 | partial | Modularity works through information hiding and limited interfaces; some resources (water, information) are less decomposable and need governance instead. |
| [us-fl-clt-193-018](https://www.leg.state.fl.us/Statutes/index.cfm?App_mode=Display_Statute&URL=0100-0199/0193/Sections/0193.018.html) | 2026 | partial | A 99-year ground lease with income-limited purchasers; the same partial match as Minnesota. |
| [us-nc-residence-163-57](https://www.ncleg.gov) | None | partial | Residence is the place where a person's habitation is fixed — a factual test, alternative to formal registration. |
| [wilke-coherence-eu-col-2020](https://www.tandfonline.com/doi/abs/10.1080/17441048.2020.1738624) | 2020 | partial | Incoherence can arise between conflict rules of different instruments, not only between the norms they select. |
| [yoeli-observable-participation](https://pmc.ncbi.nlm.nih.gov/articles/PMC3690615/) | 2014 | partial | A sign-up sheet that showed a name and unit number, visible to neighbours, nearly tripled participation in a voluntary program; the effect vanished where neighbours were unlikely to interact. |

## Rejected

| source | year | status | claim |
|---|---|---|---|
| [ru-marketplace-law](https://cyberleninka.ru/article/n/otechestvennyy-i-zarubezhnyy-opyt-regulirovaniya-marketpleysov) | 2025 | rejected | Regulates commercial platforms, not the composition of legal modules. |
