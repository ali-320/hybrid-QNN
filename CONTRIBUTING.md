# Contributing & Team Collaboration Guide

This repository supports flexible, parallel development across the entire team alongside AI coding agents (Claude Code, OpenCode, Cursor, Copilot), while staying clean and reproducible for academic supervision and external research review.

**Collaborative Policy:** Tasks and pipeline stages are **not** locked to specific individuals. Any team member (and their AI coding assistant) can pick up work in any module, provided the shared stage contracts and scientific guardrails are respected.

---

## 1. Keeping `main` Demo-Ready

Because this repository is inspected by our FYP advisors (**Dr. Hashir Moheed Kiani** & **Maajid Maqbool**) and potential research collaborators:
- **`main` must always remain clean, runnable, and passing `pytest`.**
- Never commit half-broken notebooks, raw multi-hundred-MB CSV dumps, or API keys to `main`.
- Develop new features on short-lived topic branches named `<type>/<short-topic>`:
  - `feat/chembl-curation`
  - `feat/vqc-ansatz`
  - `feat/iqp-ablation`
  - `fix/parity-bridge-tolerance`
  - `docs/g2-fidelity-results`

---

## 2. Stage Modularity & Interface Discipline

The codebase (`src/hybrid_qnn/`) is organized by pipeline stage rather than individual ownership, connected through documented file/schema contracts in [`docs/ARCHITECTURE_AND_INTERFACES.md`](docs/ARCHITECTURE_AND_INTERFACES.md):

1. **Classical Data & Featurization Stages:** `ingestion/`, `featurization/`, `selection/`, and `baselines/`.
2. **Quantum Modeling & Ablation Stages:** `quantum/` (feature maps, variational ansatz, simulator sweeps, entanglement & encoding ablations).
3. **Hardware & Evaluation Stages:** `hardware/` (PennyLane$\leftrightarrow$Qiskit parity bridge, Aer rehearsal, transpilation, QPU execution, ZNE mitigation), `evaluation/`, and `reproducibility/`.

**Interface Rule:** Anyone may refactor or extend internals inside a stage package, **provided its input/output schemas in `docs/ARCHITECTURE_AND_INTERFACES.md` remain intact**. Changing a cross-stage schema requires updating `docs/ARCHITECTURE_AND_INTERFACES.md` and noting the change in the PR/commit description so parallel work is never broken.

---

## 3. Working with AI Coding Agents Safely

When using Claude Code, OpenCode, Cursor, or Copilot:
1. Ensure the agent reads `CLAUDE.md` / `AGENTS.md` at session start.
2. Scope prompts to one stage or task at a time (e.g., *"Implement Stage 1 ChEMBL deduplication and unit tests following `docs/PREREGISTRATION_AND_PROTOCOL.md`"*).
3. Run `/check-protocol` (in Claude Code) or verify the **Pre-PR Checklist** below before committing agent-generated code.
4. Never allow an agent to silently alter pre-registered rules in `docs/PREREGISTRATION_AND_PROTOCOL.md` or `configs/experiment_default.toml`.

---

## 4. Pre-PR / Pre-Push Checklist

Before merging into `main`:
- [ ] `pytest` passes locally with zero failures.
- [ ] **No data leakage:** Scalers, normalizers, PCA, and feature selectors are `.fit()` strictly on `train` split indices.
- [ ] **No fairness skew:** Classical and quantum models read the exact same split index files and random seeds.
- [ ] **No secrets or large binaries:** `git status` and `git diff --cached` contain no `.env` tokens, IBM Quantum keys, or raw dataset dumps.
- [ ] New experiment outputs include a reproducibility manifest (config hash + seed + git commit SHA).

---

## 5. Git Upstream & Campus Network Tip

`main` is configured to track `origin/main` (`https://github.com/ali-320/hybrid-QNN.git`).

If `git pull` or `git push` hangs on Windows / campus Wi-Fi due to IPv6 blackholing or OpenSSL TLSv1.3 packet fragmentation:
```bash
# Force IPv4 and Windows Schannel HTTP/1.1:
git config http.sslBackend schannel
git config http.version HTTP/1.1

# Always pass -4 when pulling/fetching/pushing on campus networks:
git pull -4
git push -4 origin <branch-name>
```
