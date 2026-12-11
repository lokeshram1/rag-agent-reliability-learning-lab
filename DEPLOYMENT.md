# Browser deployment guide

This project is prepared for Streamlit Community Cloud. **It has not been deployed or changed on GitHub by this stage.** The app runs in deterministic demo mode without secrets, external LLMs, Docker, or paid APIs.

## Before opening Streamlit

1. The existing public repository is [`lokeshram1/rag-agent-reliability-learning-lab`](https://github.com/lokeshram1/rag-agent-reliability-learning-lab), but its current `main` branch is still the foundation-only snapshot. Stage 10 does not push or publish changes.
2. To sync this workspace version without local commands: sign in to GitHub in a browser, open that repository, create a new branch for the update, choose **Add file → Upload files**, and drag the project files/folders from the workspace folder into the page. Preserve paths such as `src/`, `tests/`, `docs/`, and `.streamlit/`. Do not upload `.git/`, `.data/`, `.chroma/`, `.env`, or any SQLite/database files. GitHub documents browser upload of files and folders and supports committing the upload to a new branch: [Adding a file to a repository](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository).
3. Review the uploaded file list and commit it to the new branch. Open a pull request and inspect the diff before merging. If this repository is already connected to a Streamlit app, merging onto its deployed branch may update that app automatically; keep the branch unmerged until you are ready.
4. Keep `.env`, `.data/`, `.chroma/`, `*.sqlite3`, `*.db`, and `.streamlit/secrets.toml` out of Git. `.gitignore` covers these generated or sensitive paths.
5. Confirm the repository root contains `app.py`, `requirements.txt`, `.streamlit/config.toml`, `src/`, `sample_data/`, and `docs/`.

## Manual browser steps

1. Sign in to GitHub and confirm you have admin access to the target repository. Streamlit Community Cloud requires a GitHub account and repository access; deployment is selected manually from the Streamlit workspace. See [Connect GitHub](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account).
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub and authorize access to the repository. No API key or Streamlit secret is required for this demo.
3. Select **Create app** and choose the existing GitHub repository, the intended branch (normally `main`), and entrypoint `app.py` at the repository root.
4. Open **Advanced settings** and select Python **3.12**, which is the current Community Cloud default documented by Streamlit and is compatible with this project's Python features.
5. Leave the Secrets field empty. The app does not use `.env.example` or require a key.
6. Review the repository, branch, and entrypoint, then choose **Deploy** yourself. Watch the startup logs in the browser. No deployment is performed automatically by this project workflow.

Streamlit Community Cloud uses the repository root as the app working directory and reads Python dependencies from `requirements.txt`; this repository keeps both alongside `app.py`. The `.streamlit/config.toml` file sets the app upload limit and disables usage-stat collection. See Streamlit's [deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [dependency guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies), and [file organization guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization).

## After startup

- Confirm the health panel says demo services are ready.
- Search a sample-document question and inspect the result metadata.
- Ask a supported question and open its citations.
- Run Evaluation Dashboard and Security Testing.
- Run Agent Workflow and inspect the persisted run details.
- If a review request is pending, test the demo review flow.

## Storage and privacy

Community Cloud storage is ephemeral. Uploaded files, Chroma vectors, SQLite demo data, observability, and review history may be reset after restart or redeploy. Do not upload confidential or regulated information. The review queue is demo-only and does not authenticate reviewers. See [known limitations](docs/known-limitations.md).
