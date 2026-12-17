# Put Satark online (free)

The audio check needs the Python server, so the simplest free setup is **one service on Render** that runs the server and the website together. You get a link like `https://satark.onrender.com`. No credit card needed.

Note: Render's free plan puts the service to sleep after 15 minutes with no visitors. The next visit takes about a minute to wake it. On showcase day, open the link a few minutes before your turn.

---

## Step 1. Put the code on GitHub

1. Sign in at github.com as `mahima032004`.
2. Click **New repository**, name it **`satark`** (the site's "Report an issue" links point to `github.com/mahima032004/satark`), make it Public, don't add a README.
3. In the project folder, open a terminal and run:
   ```bash
   git init
   git add .
   git commit -m "Satark"
   git branch -M main
   git remote add origin https://github.com/mahima032004/satark.git
   git push -u origin main
   ```
   `.gitignore` keeps `.env` (your key) and `.venv` out of GitHub.

## Step 2. Server + website on Render

1. Go to render.com, **Sign up with GitHub**.
2. **New > Web Service**, pick the `satark` repository.
3. Settings:
   - **Language / Runtime:** Docker (Render finds the `Dockerfile`)
   - **Name:** `satark` (this becomes `satark.onrender.com`; if taken, try `satark-app`)
   - **Instance type:** Free
4. Under **Environment Variables** add `GROQ_API_KEY` with your free key from https://console.groq.com/keys.
5. Click **Create Web Service**. The first build takes 3 to 5 minutes.
6. Open the link on your phone and laptop and check: landing page, both tools, `/privacy`, `/terms`, the Hindi / English switch.

Every `git push` redeploys automatically.

## Step 3. Custom domain (before you call it launched)

1. Buy a domain (for example `satark.in`) from any registrar.
2. In Render: your service > **Settings > Custom Domains > Add Custom Domain**, type the domain.
3. Render shows the DNS records to add. Add them at your registrar, wait for verification. HTTPS is set up automatically.
4. Update the link in `web/index.html` (the `og:url` line) and push.

## Other option: website on Vercel, server on Render
If you want the landing page on Vercel: deploy the `web` folder there (Framework: Other, Root directory: `web`), deploy the server on Render as above, then put the Render link in `web/js/config.js`:
```js
window.SATARK_API = "https://satark.onrender.com";
```
Demo calls work on Vercel alone; the audio check always needs the server.

## Problems
| You see | Fix |
| --- | --- |
| Audio check says speech-to-text is not set up | `GROQ_API_KEY` is missing in Render's Environment Variables. Add it and redeploy. |
| Site takes a minute to open | Free plan was asleep. It wakes on the first visit. |
| Microphone blocked | Open the site directly in Chrome or Edge, click the lock icon, allow Microphone, reload. |
