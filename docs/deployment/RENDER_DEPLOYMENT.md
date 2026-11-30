# DecentralID — Render Free Tier Deployment Guide

This guide details how to deploy the entire **DecentralID Verifiable Credential Infrastructure** on **Render's Free Tier** with zero out-of-pocket costs ($0/month).

---

## 1. Architecture on Render Free Tier

Render offers a hybrid deployment model that combines high-performance static hosting with an ephemeral Python web service:

```
┌────────────────────────────────────────────────────────┐
│                   END-USER BROWSER                     │
└───────────────┬────────────────────────┬───────────────┘
                │                        │
         (Static Assets)          (API Requests)
                │                        │
                ▼                        ▼
┌──────────────────────────────┐ ┌──────────────────────────────┐
│       decentralid-web        │ │       decentralid-api        │
│    (Render Static Site)      │ │    (Render Web Service)      │
│  - React 18 + Vite 5 SPA     │ │  - FastAPI + Python 3.11     │
│  - Free Tier (Never Sleeps!) │ │  - Free Tier (512MB, 0.1 CPU)│
│  - Automated SSL & CDN       │ │  - Ephemeral Disk + Auto-Seed│
│  - Rewrites: /* -> index.html│ │  - Native Python / Uvicorn   │
└──────────────────────────────┘ └──────────────┬───────────────┘
                                                │
                                                ▼
                                 ┌──────────────────────────────┐
                                 │   decentralid.db (SQLite)    │
                                 │   Auto-seeded with IIT Delhi │
                                 │   credentials, keys, & proofs│
                                 └──────────────────────────────┘
```

### Free Tier Realities & Optimizations

| Component | Render Service Type | Pricing | Sleep / Inactivity | Storage & Persistence |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend** | **Static Site** (`decentralid-web`) | **Free ($0)** | **Never sleeps!** Instant load from Render Global CDN. | Hosted on CDN edge nodes. |
| **Backend** | **Web Service** (`decentralid-api`) | **Free ($0)** | Sleeps after 15 min of inactivity; wakes up in ~30–50s on first request. | Ephemeral filesystem. Auto-seeder repopulates demo state on cold start. |
| **Database** | **SQLite (Default)** | **Free ($0)** | Persistent during active session; repopulated on startup via `AUTO_SEED=true`. | No expiration (unlike Render free PostgreSQL which expires after 30 days). |

> [!TIP]
> **Why this architecture is ideal**: Because the frontend is deployed as a **Render Static Site**, visitors immediately see the DecentralID portal load instantly without waiting for a backend cold start. The backend handles the first API request and wakes up automatically.

---

## 2. Fast Deployment via Render Blueprint (Recommended)

This repository includes a pre-configured `render.yaml` Blueprint file that sets up both the backend web service and the frontend static site with the correct environment variables and CORS headers.

### Step-by-Step Blueprint Deployment

1. **Push your repository to GitHub**:
   Ensure your changes are committed and pushed to your GitHub repository:
   ```bash
   git add .
   git commit -m "feat: Add Render blueprint and deployment configuration"
   git push origin main
   ```

2. **Log in to Render**:
   - Navigate to [https://dashboard.render.com](https://dashboard.render.com).
   - Sign in with your GitHub account.

3. **Deploy the Blueprint**:
   - Click the **New +** button in the top right corner.
   - Select **Blueprint**.
   - Connect your **DecentralID** repository.
   - Render will parse `render.yaml` and display the two services to be created:
     - `decentralid-api` (Web Service)
     - `decentralid-web` (Static Site)
   - Click **Apply**.

4. **Automatic Provisioning**:
   - Render will build and deploy both services concurrently.
   - Once completed, you will receive two public URLs:
     - Backend: `https://decentralid-api.onrender.com`
     - Frontend: `https://decentralid-web.onrender.com`

---

## 3. Manual Dashboard Deployment (Alternative)

If you prefer to configure each service manually via the Render Web Dashboard without using the Blueprint:

### Step 1: Create the Backend Web Service

1. On the Render Dashboard, click **New +** $\rightarrow$ **Web Service**.
2. Connect your GitHub repository.
3. Configure the settings:
   - **Name**: `decentralid-api`
   - **Region**: `Oregon (US West)` (or closest to your users)
   - **Branch**: `main`
   - **Root Directory**: *(leave blank)*
   - **Runtime**: `Python 3`
   - **Build Command**: `bash scripts/render_build.sh`
   - **Start Command**: `bash scripts/render_start.sh`
   - **Instance Type**: `Free`
4. Expand **Advanced** and add the following **Environment Variables**:
   | Key | Value | Purpose |
   | :--- | :--- | :--- |
   | `PYTHON_VERSION` | `3.11.8` | Ensures Python 3.11 runtime |
   | `ENVIRONMENT` | `demo` | Enables demo mode and permissive session fallbacks |
   | `AUTO_SEED` | `true` | Auto-populates credentials and demo records if DB is empty |
   | `DATABASE_URL` | `sqlite+aiosqlite:///./decentralid.db` | Zero-setup database |
   | `SECRET_KEY` | *(Click "Generate" or enter 32+ random characters)* | Cryptographic session signing |
   | `SECURE_COOKIE` | `true` | Enforces HTTPS-only cookies |
   | `SAME_SITE_COOKIE` | `none` | Allows cross-origin session cookies between web & api |
   | `CORS_ORIGINS` | `https://decentralid-web.onrender.com,http://localhost:5173` | Allowed frontend origins |
   | `ALLOWED_SIWE_DOMAINS` | `localhost,127.0.0.1,decentralid.org,app.decentralid.org,*.onrender.com` | Allowed SIWE auth domains |
5. In **Health Check Path**, enter: `/api/v1/health/live`.
6. Click **Create Web Service**.

### Step 2: Create the Frontend Static Site

1. On the Render Dashboard, click **New +** $\rightarrow$ **Static Site**.
2. Connect your GitHub repository.
3. Configure the settings:
   - **Name**: `decentralid-web`
   - **Region**: `Oregon (US West)`
   - **Branch**: `main`
   - **Root Directory**: *(leave blank)*
   - **Build Command**: `cd frontend && npm install && npm run build`
   - **Publish Directory**: `./frontend/dist`
4. Expand **Advanced** and add the **Environment Variable**:
   | Key | Value |
   | :--- | :--- |
   | `VITE_API_URL` | `https://decentralid-api.onrender.com/api/v1` |
   *(Replace with your actual backend URL if named differently)*
5. Add a **Rewrite Rule** (Required for React Router client-side navigation):
   - Go to the **Redirects / Rewrites** tab in your Static Site settings.
   - Click **Add Rule**.
   - **Type**: `Rewrite`
   - **Source**: `/*`
   - **Destination**: `/index.html`
   - Click **Save Changes**.
6. Click **Create Static Site**.

---

## 4. Environment Variables Reference

### Backend (`decentralid-api`)

| Variable | Default Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `PYTHON_VERSION` | `3.11.8` | Yes | Specifies Python 3.11 for Render build environment. |
| `ENVIRONMENT` | `demo` | Yes | `demo` or `production`. In `demo` mode, seeded session fallback is enabled. |
| `AUTO_SEED` | `true` | Yes | Automatically seeds IIT Delhi institutional credentials on container boot. |
| `SECRET_KEY` | *(generated)* | Yes | Must be at least 32 characters in production. |
| `DATABASE_URL` | `sqlite+aiosqlite:///./decentralid.db` | Yes | SQLAlchemy async connection string. |
| `SECURE_COOKIE` | `true` | Yes | Set to `true` on Render since all traffic is served over HTTPS. |
| `SAME_SITE_COOKIE` | `none` | Yes | `none` allows cross-subdomain credentials between frontend and API. |
| `CORS_ORIGINS` | *(see above)* | Yes | Comma-separated list or JSON array of allowed origins. |
| `ALLOWED_SIWE_DOMAINS` | `*.onrender.com,...` | Yes | Authorized domains for Sign-In with Ethereum challenge verification. |

### Frontend (`decentralid-web`)

| Variable | Default Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `VITE_API_URL` | `https://decentralid-api.onrender.com/api/v1` | Recommended | URL pointing to the backend API. Auto-resolves if services share base name. |

---

## 5. Verification & Health Probes

Once deployed, verify the system components:

1. **Backend Health Check**:
   ```bash
   curl -i https://decentralid-api.onrender.com/api/v1/health/live
   ```
   Expected response:
   ```json
   {
     "status": "ok",
     "environment": "demo",
     "timestamp": "2026-11-30T...",
     "version": "1.0.0"
   }
   ```

2. **Database Readiness Probe**:
   ```bash
   curl -i https://decentralid-api.onrender.com/api/v1/health/ready
   ```
   Checks database connectivity, blockchain configurations, and storage health.

3. **Open the DecentralID Application**:
   - Navigate to `https://decentralid-web.onrender.com` in your browser.
   - You should see the **Platform Overview** with live statistics.
   - Navigate to **Institutional Issuer Portal** to view IIT Delhi credentials.
   - Navigate to **Holder Wallet** to view issued verifiable credentials.
   - Navigate to **Independent Verification Portal** to verify presentations without connecting a wallet.

---

## 6. Optional: Using Render Managed PostgreSQL

If you require persistence beyond ephemeral restarts and do not want to rely on the startup auto-seeder:

1. In the Render Dashboard, click **New +** $\rightarrow$ **PostgreSQL**.
2. Plan: **Free** (1 GB storage, 30-day trial).
3. Once created, copy the **Internal Database URL** (e.g., `postgres://user:pass@host/db`).
4. Update `DATABASE_URL` in your `decentralid-api` settings to this connection string.
   *(DecentralID automatically maps `postgres://` to `postgresql+asyncpg://` at runtime).*

---

## 7. Troubleshooting & FAQs

### Q: Why does the first request take 30–50 seconds?
**A**: Render's Free Web Service spins down after 15 minutes of inactivity. The first incoming HTTP request automatically triggers a cold start. Subsequent requests respond in milliseconds.

### Q: Does the user need an Ethereum wallet to view the demo?
**A**: No. In `demo` mode, DecentralID automatically provides authenticated session access to seeded institutional officer accounts (IIT Delhi Approver Dean and Rahul Sharma Holder Wallet) so anyone can explore all 12 core product flows immediately.

### Q: How do I attach a custom domain?
**A**:
1. Go to your Static Site (`decentralid-web`) or Web Service (`decentralid-api`) settings in Render.
2. Under **Custom Domains**, click **Add Custom Domain** (e.g. `app.yourdomain.com`).
3. Add the CNAME or ALIAS records in your DNS provider (e.g., Cloudflare, GoDaddy).
4. Update `CORS_ORIGINS` and `ALLOWED_SIWE_DOMAINS` on the backend to include your custom domain.
