# Research and publication plan (draft for supervisor discussion)

## Working research questions

1. How accurately can Samacheer Kalvi Tamil and English Maths and Science books be turned into machine-readable text, and which errors matter most?
2. On an 8 GB CPU-only PC, which helps more: retrieval, fine-tuning, or both, and how does this differ between Tamil and English?
3. How do general multilingual small models compare with Tamil-adapted ones on school Maths and Science?
4. Does using the tutor improve learning or engagement for rural middle school students?

## Papers

| No. | Type | Topic | Needs before writing |
|---|---|---|---|
| C1 | Conference / workshop | Textbook extraction and a Tamil-English curriculum evaluation set | All 28 books processed, error analysis, reviewed test set |
| C2 | Conference | Offline comparison of small models, with and without retrieval | C1 test set, 5 systems per model |
| J1 | Journal | Complete system: data, training, retrieval, offline deployment | C1 and C2 results, device measurements |
| J2 | Journal | Classroom study with students and teachers | Ethics approval, consent, study design |

## Venues to consider (confirm scope, indexing and dates yourself)

- [AIED 2027](https://www.aied-conference.org/2027/important-dates), Adelaide, 18 to 23 July 2027. Main track abstracts due 22 January 2027, papers due 1 February 2027 (AoE). This is only about two months away, so it is realistic only if data work starts immediately.
- DravidianLangTech workshop and ICON: natural fits for the language work (2027 calls not checked).
- Journal candidates: ACM TALLIP, Language Resources and Evaluation, Education and Information Technologies (indexing and CFR listing not checked).
- IConSCEPT, if you resume the earlier paper plan.

## Anna University requirement

Check Clause 16 of the Ph.D. Regulations 2025 on [cfr.annauniv.edu](https://cfr.annauniv.edu/research/academics/faq.php) with your supervisor. A summary of a third-party copy suggested that journals must be on the CFR list, at least one full-length article is required (two for early submission), and conference papers do not count. This was **not verified** from the official text.

## Writing habit

Weekly: add problems with evidence (`bf.py problem add`), keep every evaluation file in `research/results/`, and note decisions in `research/diary.md`. Report failed attempts too. Never report a number that no saved result file supports.
