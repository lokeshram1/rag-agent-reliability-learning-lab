# Final project checklist

## Project quality

- [ ] App starts from root `app.py` and shows healthy demo services.
- [ ] Sidebar navigation links reach all major sections.
- [ ] Demo data, upload, retrieval, RAG, evaluation, security, workflow, observability, review, and learning guide are available.
- [ ] Loading, empty, success, and safe error states are visible where relevant.

## Privacy and configuration

- [ ] No API key is required; no credentials are committed.
- [ ] `.env`, `.data/`, `.chroma/`, local database files, and `.streamlit/secrets.toml` are ignored.
- [ ] Routine telemetry stores a question hash and step metrics rather than full questions or document contents.
- [ ] Only fictional or non-sensitive documents are used in the public demo.

## Verification

- [ ] All learning-lab tests pass in the cloud development environment.
- [ ] Ruff checks and format check pass.
- [ ] `git diff --check` passes.
- [ ] Streamlit AppTest and clean startup checks pass.
- [ ] README and deployment/portfolio guides reflect the current app.

## Optional manual deployment

- [ ] Latest source is present in the intended GitHub repository and branch.
- [ ] GitHub and Streamlit Community Cloud accounts are available and connected.
- [ ] App entrypoint is `app.py`; Python is selected as 3.12; no secrets are added.
- [ ] I have reviewed the public-data and ephemeral-storage limitations.
- [ ] I choose whether to click Deploy in Streamlit Community Cloud.

## Portfolio presentation

- [ ] I personalize `PORTFOLIO_SUMMARY.md` to accurately describe my contribution.
- [ ] I rehearse `FINAL_DEMO_SCRIPT.md`.
- [ ] I describe benchmark results as small educational checks, not broad guarantees.
- [ ] I can explain limitations and production improvements.
