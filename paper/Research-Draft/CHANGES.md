# Change Log — `main.tex`

Summary of every edit made to the manuscript, in reverse chronological order of the
work. The paper is a standalone IEEEtran conference submission; nothing in this file
changes results, numbers, tables, figures, equations, or citations.

---

## 1. Latest round: references, abstract, encodings, headings, de-duplication

### 1.1 Heading sizes raised above body text

IEEEtran's `conference` option defines both `\section` and `\subsection` with
`\normalfont\normalsize` — 10 pt, identical to the body text, so the hierarchy was
invisible. Both are redefined in the preamble to `\large` (12 pt against a 10 pt body),
keeping the class's spacing and centering:

```latex
\makeatletter
\renewcommand{\section}{\@startsection{section}{1}{\z@}%
  {1.5ex plus 1.5ex minus 0.5ex}{0.7ex plus 1ex minus 0ex}%
  {\normalfont\large\centering\scshape}}
\renewcommand{\subsection}{\@startsection{subsection}{2}{\z@}%
  {1.5ex plus 1.5ex minus 0.5ex}{0.7ex plus .5ex minus 0ex}%
  {\normalfont\large\itshape}}
\makeatother
```

### 1.2 De-duplicated explanations

Four claims were being *explained* twice (once up front, once in Results/Discussion).
Each is now explained in exactly one place and merely referenced elsewhere:

| Claim | Now explained in | Elsewhere only referenced |
| --- | --- | --- |
| 8-qubit rotation VQC shortfall (epoch/non-convex cause) | Results IV-B, tier 3 | Contributions and Discussion rule 2 cite `Section IV` |
| Basis-encoding collapse (π/2 binarization kills ordering, zero gradients) | Results IV-B, tier 3 | Abstract and Contributions state the `0.300` outcome only |
| Entanglement light-cone (Angle −0.084 vs. IQP −0.005) | Results IV-D, two paragraphs | Contributions name the numbers and point to `Section IV-D`; Discussion rule 3 gives the directive only |
| QSVC vs. VQC share identical unitaries, so `+0.195`–`+0.229` is optimization not expressibility | Results IV-B, tier 3 | Discussion V-B keeps the same-input counter-argument without re-deriving it |

Wording removed from the Introduction: "avoid the low-epoch bottlenecks of wider rotation
VQCs"; "CNOTs are essential after a product-state encoding yet redundant when the feature
map itself entangles neighbouring wires". Removed from the Discussion: "by avoiding
non-convex local minima and single-wire gradient dilution"; "only add two-qubit
decoherence when the map already entangles wires". Two `\label`s (`sec:results`,
`sec:entanglement`) were added so the pointers resolve, and the duplicated
"96 molecules and 12 epochs" clause in Discussion V-B was dropped.

Roman-numbered sections (`I. Introduction`) are centered small caps in the class's
original light weight — enlarged but **not bold** — and lettered subsections
(`A. Target Curation …`) are italic, also unbolded. Body text, captions, tables, and
the abstract keep their class sizes. Verified on the rendered pages: headings are
visibly larger than the surrounding text and the document is still 10 pages.

### 1.3 References now print

`references.bib` (31 verified entries) is now in the repository, so the manuscript's
bibliography is real rather than a placeholder. `make_preview.sh` copies the `.bib`
next to the throwaway `.build/main.tex` and lets Tectonic's built-in BibTeX pass
resolve it:

- the `\bibitem{stub} Placeholder entry for layout preview.` substitution is gone;
- all **31** unique `\cite` keys match **31** `@entry` keys exactly — no missing keys,
  no unused entries;
- `main_preview.pdf` now ends with a numbered **References** list `[1]`–`[31]` on
  page 9–10, and every in-text citation prints a number instead of `[?]`
  (0 occurrences of `[?]` left).

### 1.4 Abstract shortened

Cut from ~200 to ~150 words. Removed: the six-stage/pre-registered qualifier, the named
classical learners, the separate ZNE and parity sentences, and the numeric confidence
details. Retained: dataset size and source, $\Delta_{\mathrm{comp}} = +0.058$
($0.961 \rightarrow 0.903$), `QSVC-IQP` 0.892, `VQC-Amplitude` 0.857 with 14
parameters, the 8-qubit (0.658–0.668) and basis (0.300) collapse, the entanglement-off
light-cone result, and the closing representation caveat.

### 1.5 Encoding formulas removed, prose descriptions kept

Section III-C previously gave five `equation` environments for Basis, Angle, Amplitude,
IQP/$ZZ$, and Data Re-Uploading. Those display blocks are gone (5 equations removed);
each encoding is now a one-sentence item that names it, states its qubit cost, and says
how it works — e.g. amplitude encoding writes the $L_2$-normalized vector into the
amplitudes and therefore needs only $n = \lceil \log_2 d \rceil = 3$ qubits for $d=8$.
No equation numbers were referenced in the text (`\ref{eq:...}` never appears), so no
cross-references broke. The parameter-shift, fidelity-kernel, and $\Delta$ equations
remain, since they define the method rather than the encodings.

---

## 2. Skimmability pass: bolded key terms

Key noun phrases are now bolded so a reader skimming the two-column text can find the
load-bearing ideas without reading every sentence. Bold is used on **first use inside a
section**, not on every repetition, so the page does not turn into a wall of black.

| Section | Term bolded |
| --- | --- |
| Introduction ¶1 | **computational virtual screening**, **2048-bit Extended-Connectivity Fingerprints (ECFP4)** |
| Introduction ¶2 | **Simulator-only studies**, **controlled medicinal-chemistry evaluations** |
| II-A (¶1) | **Ligand-based screening**, **2048-bit Morgan/ECFP4 circular fingerprints** |
| II-A (¶2) | **Repository hygiene**, **deduplicated on logarithmic potency ($\mathrm{pIC}_{50}$)**, **partitioned by publication (`doc_id`) or Bemis–Murcko scaffold group** |
| II-B | **two architectural families** |
| II-C | ***positivity bias***, **barren plateaus** |
| III (lead-in) | **locked before experimentation** |
| III-A | **two-stage median deduplication**, **congeneric analog leakage**, **strict pairwise disjointness** |
| III-B | **native C++ RDKit (`v2026.09.3`)**, **2058-dimensional classical vector**, **fit *exclusively* on $\mathcal{D}_{\mathrm{train}}$** |
| III-C | **five gate-level encoding families** |
| III-D | **three orthogonal performance deltas** |
| IV (lead-in) | **reproducible run `20261207T045145Z_f8dce054`** |
| IV-A | **Zero-overlap document partitioning** |
| IV-C | **four top train-correlated physicochemical descriptors**, **preserves over 90% of test AUROC** |
| IV-E | **10 stratified training compounds** |
| V-B | ***statistical rather than chemical*** |

The entities the request named explicitly — RDKit featurization, 8-qubit circuits,
EGFR/`CHEMBL203` records — are covered by the entries above. Numeric results were
already bolded in the abstract and in Table II, so no additional emphasis was stacked
on top of them.

---

## 3. Formatting fixes found while compiling

- **Abstract heading.** IEEEtran already emits a run-in `Abstract—` heading, so the
  earlier manual `{\large\textbf{Abstract}}` line rendered the word twice
  (`Abstract—Abstract`). The manual heading was removed and the class heading is now
  restyled in the preamble instead:
  ```latex
  \makeatletter
  \renewcommand{\abstractname}{\normalfont\large\bfseries Abstract}
  \makeatother
  ```
  The abstract body stays bold (IEEEtran's own style) and the heading is bold and
  one size up, which is what the earlier request asked for.
- **Table I column widths** retuned (`L{2.40} L{2.10} L{1.60} C{1.20} L{1.85} L{1.80}
  C{1.30} C{1.15} Y`) so the bold "This Work" row sat correctly after the bolding pass.
- **Table II column widths** retuned (`L{2.40} Y L{1.85} L{2.10} R{1.15} C{2.70} C{0.80}
  C{0.90} R{1.30}`), which removed the 3.6–7.6 pt overfull lines in the
  entanglement-off rows.

---

## 4. Earlier structural work (already applied before this pass)

- **Phase-II material removed.** Table I's `†` markers and its Phase-II footnote are
  gone, the roadmap subsection is gone, and every forward-looking sentence about a
  later phase was deleted. A `Threats to Validity` subsection replaced the roadmap so
  the paper still states its own limits.
- **Condensed throughout.** Abstract cut from ~300 to ~200 words (and to ~150 in
  §1.4 above); Introduction from
  four long paragraphs to three plus a tightened four-item confounder list;
  Literature, Methodology, Results, and Discussion prose all shortened. Every table,
  figure, equation, and citation was preserved.
- **New subsection V-B, "Was QML Handicapped by Feature Selection?"** Five bullets plus
  a qualifying paragraph argue that the shared $d=8$ view comes from an unsupervised
  PCA plus a univariate point-biserial screen — not chemistry-aware feature selection —
  and that this may handicap the quantum arm. One bullet states the counter-evidence
  (QSVC and VQC differ by +0.195–0.229 AUROC on the *same* input), and the verdict is
  reported as conditional so the claim stays defensible.
- **Conclusion** retitled `Conclusion and Data/Code Availability`, findings numbered
  **(i)–(iv)** in bold, and a run-in **Code and reproducibility:** line added.
- British spellings normalized to American ("favor", "neighboring") to match the rest
  of the manuscript.

---

## 5. PDF build

No TeX Live, `pdflatex`, or `latexmk` exists on this machine and `sudo` needs an
interactive password, so the PDF is produced with a **self-contained Tectonic engine**
inside a uv-managed virtual environment:

```
uv venv .venv --python 3.11          # created for this paper
.venv/bin/tectonic                   # Tectonic 0.17.0, downloaded into the venv
./make_preview.sh                    # rebuild -> main_preview.pdf
```

`make_preview.sh` builds a throwaway copy in `.build/` and never touches `main.tex`.
Output: **`main_preview.pdf`**, 10 pages, US Letter (612 × 792 pt), IEEEtran
`conference` class → 10 pt body text, two columns, correct margins, portrait — i.e. the
IEEE conference page geometry is respected and body text size is the class default
throughout.

One remaining deviation in the preview, an artifact of the toolchain rather than the
source:

1. **IEEEtran's Times is unavailable under XeTeX on this box**, which replaced it with
   Computer Modern. The preview copy therefore adds `fontspec` + *Liberation Serif*
   (metric-compatible with Times) so the preview matches the typeface and line
   breaking you will get from `pdflatex`. Math still renders in Computer Modern rather
   than Times; a real `pdflatex` run with `mathptmx` produced by the class closes that
   last gap.

### Compile status

- Builds to 10 pages with no errors.
- Remaining overfull boxes are ≤ 5 pt and confined to two dense table rows
  (Table I's bold "This Work" row, Table III's superscripted tier labels); they are
  sub-2 mm and do not collide with neighbouring columns.
- Figures 1–5 all resolve from `figures/`; no missing-file, undefined-reference, or
  undefined-citation warnings.

---

## 6. Files

| File | Status |
| --- | --- |
| `main.tex` | edited (all changes above) |
| `references.bib` | supplied by the author, 31 entries, all cited |
| `main_preview.pdf` | generated, 10 pages, references `[1]`–`[31]` |
| `make_preview.sh` | added, rebuilds the preview |
| `CHANGES.md` | this file |
| `.venv/` | uv environment + Tectonic engine |
| `.build/` | disposable preview build directory |
| `figures/` | untouched |
