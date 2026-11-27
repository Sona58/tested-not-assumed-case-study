# Corpus construction (automated, reproducible)

Run by `auto/build_corpus.py`; no human screening.

1. **Source:** arXiv API (openly accessible, stable identifiers, open full texts, so anyone can repeat the analysis).
2. **Query** (title/abstract fields, submissions from 2014-01-01 to the retrieval date): `quantum` AND (music OR musical
   OR melody OR melodic OR "algorithmic composition" OR "music composition" OR creative OR creativity OR artistic OR
   "quantum art" OR "generative art" OR poetry OR "sound synthesis" OR sonification). Raw API responses are archived.
3. **Automatic screening** (title + abstract):
   S1 a quantum-computing term must appear (qubit, quantum circuit/computer/computing/annealing/algorithm, QAOA, Grover,
   variational quantum, quantum machine learning, Qiskit, IBM Q, quantum walk, D-Wave, ...);
   S2 a creative-domain term must appear (music, melody, creativity, artistic, poetry, sound synthesis, ...);
   E1 exclude quantum-inspired methods without quantum computation; E2 exclude surveys, reviews and perspectives
   (title); E3 exclude quantum-cognition / quantum-like models without quantum computation.
4. **Sampling:** if more than 60 papers are eligible, a simple random sample of 60 is drawn with a fixed seed (2026);
   otherwise all are used. Supplementary open-access papers outside arXiv are listed in `extra_sources.csv` and
   passed through the same screening rules after text extraction.
5. **Full text:** only papers whose open full text can be downloaded and extracted (> 3000 characters) are coded; all
   exclusions and their reasons are logged (`corpus/fulltext_log.csv`, `corpus/manifest.csv`).
6. **Recall check:** `seed_papers.csv` lists 16 arXiv papers on quantum music/creative AI compiled independently of the
   query (found by searching, each identifier checked). The share of the list retrieved and passing screening is
   reported. `expected_exclusions.csv` lists two papers the screening rules should remove (negative controls).
7. **Pre-registration:** before running on the corpus, deposit the codebook, lexicon (v1.1), query and code on Zenodo or
   OSF with a timestamp, so the rules provably predate the results.
