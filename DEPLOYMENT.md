# Deployment

## GitHub

1. Create an empty public repository named `WAITLAB` in the intended GitHub account.
2. From this directory run `git init`, `git add .`, inspect `git status`, and commit the verified release.
3. Add the GitHub remote and push the default branch. Do not add generated environments, caches, secrets, or local paths.

## Streamlit Community Cloud

**Production app:** https://ghfupthals7m3sza4lukku.streamlit.app/

The public deployment tracks `Aayush-Kadam/WaitLab`, branch `main`, entry point `app.py`, with no application secrets.

1. Sign in at Streamlit Community Cloud with the GitHub account that owns the repository.
2. Create an app from the repository and select `app.py` as the entrypoint.
3. Use Python 3.12. No secrets are required.
4. Deploy, open the public URL, and exercise all five tabs.

Local smoke command:

```bash
python -m streamlit run app.py --server.headless true
```

The deployment is ready for account-authenticated publication. A live URL must not be claimed until the GitHub push and cloud health check succeed.
