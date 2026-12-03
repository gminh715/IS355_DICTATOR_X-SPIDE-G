# Week 5 LNCS citation audit — 3 December 2026

Scope: `final_report/IS355_Week5_Report_LNCS_Template/main.tex` and `references.bib`. The Week 5 submission uses this LNCS paper. This is a citation audit, not a fresh experimental replication or a claim that every cited paper was reviewed in full.

## Changes

- Removed the group's own `repo` bibliography entry and every `\cite{repo}`. Its URL remains only in the abstract's code availability footnote, as required by the assignment; the Code and Data Availability statement has no numbered self-citation. Other researchers' official code/data repositories remain cited for dataset provenance.
- Replaced LightGBM's unverified `10.5555/...` DOI field with the official NeurIPS proceedings URL. Used the publisher's BibTeX metadata without adding unverified page numbers.
- Replaced SHAP's mixed conference/arXiv metadata with the official 2017 proceedings URL; added the 2020 TreeSHAP paper where TreeSHAP is described.
- Corrected ProvAuditChain to publisher-deposited pages **1156–1160**, and used the second author's family name as deposited by the publisher. Its conference-hosted PDF instead prints 1155–1159; the deposited final publication metadata is used consistently.
- Removed unverified publication years for the Unica dataset and Solidity documentation; supplied access dates, and pinned Solidity documentation to version 0.8.30.
- Corrected the EIP-712 claim: typed-data domain separation does not itself provide replay protection.
- Replaced the generalization that 60–80% of all Ethereum deployments are clones with a statement restricted to the studies' sampled corpora. Their cloning results motivate our leakage experiment; they do not directly establish ML leakage.
- Removed an unsupported claim that symbolic analysis necessarily raises latency and the untested explanation of the reproduced F1 discrepancy.
- Removed the asserted Sepolia EIP-8037 activation date and causal attribution of measured gas differences to that proposal. The official EIP page is a Last Call proposal and does not establish the claimed activation date. Added the proposal as a source and recorded the unverified fork attribution as a validity limitation. Measured gas values are unchanged; historical figure/log labels are explicitly qualified.
- Removed unverified code-availability and clone-guard assertions from the related-work comparison. “Not assessed” is an audit boundary, not a claim that the original work lacks a guard.

## Source verification

Metadata and claim support are separate checks. Publisher-deposited Crossref metadata establishes bibliographic identity, not the truth of every sentence citing it.

| BibTeX key | Metadata source / support checked |
|---|---|
| `pennella2025xspide` | [IEEE publication DOI](https://doi.org/10.1109/ACCESS.2025.3569565); publisher-deposited title, authors, year, volume, pages and DOI match. |
| `liang2024ponziguard` | [ACM publication](https://doi.org/10.1145/3597503.3623318), article 64, 12 pages; author-hosted paper supports CRBG description. |
| `akor2025provauditchain` | [Publisher metadata](https://api.crossref.org/works/10.1109/ICTC66702.2025.11388677); [conference PDF](https://d2j16w31g89z0j.cloudfront.net/site/ictc2025/abs/E06-5.pdf) supports signed provenance, Arbitrum Sepolia and approximately 173k gas/cycle. Gas scope differs from our quorum finalizations. |
| `chen2018ponzi` | [ACM DOI](https://doi.org/10.1145/3178876.3186046); publisher metadata matches authors, title/subtitle, year and pages. |
| `bartoletti2020dissecting` | [Elsevier DOI](https://doi.org/10.1016/j.future.2019.08.014), author-hosted final paper; Ponzi mechanisms and metadata checked. |
| `chen2021sadponzi` | [Author-hosted ACM paper](https://www4.comp.polyu.edu.hk/~csxluo/SADPonzi.pdf), vol. 5(2), article 26, 30 pages; semantic/symbolic method supported. |
| `grech2019gigahorse` | [IEEE DOI](https://doi.org/10.1109/ICSE.2019.00120); publisher metadata matches. |
| `contro2021ethersolve` | [IEEE DOI](https://doi.org/10.1109/ICPC52881.2021.00021); publisher metadata matches. |
| `he2020clones` | [Springer DOI](https://doi.org/10.1007/978-3-030-51280-4_35); metadata matches; author preprint checked for corpus and clone scope. |
| `kondo2020cloning` | [Springer article](https://link.springer.com/article/10.1007/s10664-020-09852-5); metadata and 79.2% finding restricted to studied verified-source contracts checked. |
| `nadeau2003inference` | [Springer article](https://link.springer.com/article/10.1023/A:1024068626366); metadata and dependence/variance correction scope checked. |
| `holm1979simple` | [JSTOR original issue](https://www.jstor.org/stable/i412579), [article](https://www.jstor.org/stable/4615733); title, year, issue and pages checked. Crossref requests were rate-limited, not evidence of an invalid DOI. |
| `broder1997resemblance` | [IEEE DOI](https://doi.org/10.1109/SEQUEN.1997.666900); publisher metadata matches; cited for document resemblance/shingling, not for our Ethereum-specific parameters. |
| `ke2017lightgbm` | [Official NeurIPS record and BibTeX](https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html). |
| `chen2016xgboost` | [ACM DOI](https://doi.org/10.1145/2939672.2939785); publisher title/subtitle, authors, pages and year match. |
| `breiman2001random` | [Springer DOI](https://doi.org/10.1023/A:1010933404324); publisher metadata matches. |
| `lundberg2017shap` | [Official NeurIPS record and BibTeX](https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html); supports the general SHAP framework. |
| `lundberg2020tree` | [Original TreeSHAP article](https://doi.org/10.1038/s42256-019-0138-9); author full text and bibliographic identity checked, 2(1), 56–67, 2020. |
| `eip712` | [Official EIP](https://eips.ethereum.org/EIPS/eip-712); authors, date, typed signing, domain separation and explicit absence of replay protection checked. |
| `eip8037` | [Official EIP](https://eips.ethereum.org/EIPS/eip-8037); title, authors, creation year and Last Call status checked. It does not verify Sepolia activation. |
| `pennella2025repo` | [Original author's repository](https://github.com/LucaPennella/x-spide-smart-ponzi-detection); source/data provenance. |
| `liang2024repo` | [Original PonziGuard repository](https://github.com/PonziDetection/PonziGuard); source/data provenance. |
| `unica2021ponzi` | [Original dataset repository](https://github.com/blockchain-unica/ethereum-ponzi); title and provenance; publication year left unspecified. Historical BibTeX key retained to avoid needless renaming. |
| `soliditymetadata` | [Official versioned Solidity documentation](https://docs.soliditylang.org/en/v0.8.30/metadata.html); CBOR metadata suffix and two-byte length field. Publication year left unspecified. |

## Validation

- Proper BibTeX parser and compiled AUX select 24 entries; no missing keys, duplicate keys, duplicate DOIs or duplicate titles.
- Two offline “missing year” warnings are intentional for undated living resources, each with an access date; eight “no DOI” notices are legitimate online/proceedings resources with canonical URLs.
- pdfLaTeX → BibTeX → pdfLaTeX twice: 15 pages, no undefined citations/references. Bibliography uses the supplied `splncs04` style.
- The citation correction does not change experiment measurements or hypothesis verdicts.
- The revised report is versioned separately as `v1.0.1-report`; the original `v1.0-report` tag is preserved. The deck retains its original experiment/code freeze; this revision changes the paper and submission packaging.

## Subsequent presentation cleanup

In `v1.0.2-report`, the group requested removal of visible commit hashes and internal filenames from the paper and slides. This presentation-only revision keeps the citation corrections above; source commit and version metadata remain in the submission manifest and Git history. Scientific measurements are unchanged.
