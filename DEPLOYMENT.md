# Browser deployment guide

The current live application is [RAG and Agent Reliability Learning Lab](https://rag-agent-reliability-learning-lab.streamlit.app/). The app is hosted on Streamlit Community Cloud and uses the GitHub repository [lokeshram1/rag-agent-reliability-learning-lab](https://github.com/lokeshram1/rag-agent-reliability-learning-lab). This guide describes the existing deployment and how to publish reviewed repository changes; this workspace does not push, merge, or deploy changes automatically.

## Current deployment

The app entrypoint is the repository-root `app.py`, with dependencies in `requirements.txt`. It runs in deterministic demo mode without secrets, paid APIs, Docker, AWS, Google Cloud, PostgreSQL, or an external LLM. Check the Streamlit Community Cloud app settings for the exact deployment branch before publishing. The GitHub default branch and the configured Streamlit branch may differ.

## Publish reviewed changes

1. Push or upload the changes to a feature branch in the GitHub repository. Keep `.env`, `.data/`, `.chroma/`, `*.sqlite3`, `*.db`, and `.streamlit/secrets.toml` out of Git.
2. Review the changed files and open a pull request against the branch configured in Streamlit Community Cloud (often `main`).
3. Merge only after the changes have been reviewed and the tests have passed. Community Cloud may rebuild the app when the configured branch changes.
4. In Streamlit Community Cloud, inspect the app's repository, branch, and `app.py` entrypoint settings. If the app is not connected to the intended repository/branch, update those settings in the browser.
5. After the rebuild, open the live URL and confirm the health panel and sample question flow. Review startup logs if the app does not start.

## New deployment setup (only if needed)

If the existing Community Cloud app connection is unavailable or you are intentionally creating a different app, sign in at [Streamlit Community Cloud](https://share.streamlit.io/), authorize the GitHub repository, and select the repository, deployment branch, and root `app.py`. Leave Secrets empty for demo mode. Deployment is a manual account action; this project does not perform it. See Streamlit's [deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [dependency guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies), and [file organization guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization).

## Storage and privacy

Uploads, Chroma vectors, SQLite metadata, observability, and review history are stored in a randomly named workspace for each Streamlit browser session. The reset button only clears the current session workspace. This separates visitors in the demo but is not authentication or a production-grade tenant security boundary. Community Cloud storage is ephemeral and may be cleared after restart or redeploy. Do not upload confidential or regulated information. The review queue is demo-only and does not authenticate reviewers. See [known limitations](docs/known-limitations.md).
