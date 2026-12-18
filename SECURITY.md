# Security

ReelForge is a local app: by default the server listens only on `127.0.0.1` (your own computer), and requests that change anything require a custom header so other websites can't trigger them from your browser.

- Your AI key (optional) is stored in `data/settings.json` with owner-only file permissions where the OS supports it. It is sent only to the API address you enter.
- Starting with `HOST=0.0.0.0` exposes ReelForge to your network **without a login**. Only do this on networks you trust.
- Uploaded recordings are stored in `data/uploads/`. Deleted videos are moved to `data/trash/`, not erased.

To report a vulnerability, please open a private security advisory on GitHub (**Security → Report a vulnerability**) rather than a public issue.
