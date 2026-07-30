# ComfyRunner Web

Modern SaaS landing and download site for ComfyRunner desktop application.

## Getting Started

### 1. Install Dependencies

```bash
npm install
```

### 2. Set Up Environment Variables

Create a `.env.local` file in the root of the `comfyrunner-web` directory:

```bash
cp .env.example .env.local
```

Then edit `.env.local` and set your configuration:

```env
# API Configuration
# The base URL of your backend API server
# Note: API calls are proxied through Next.js API routes to avoid CORS issues
# This URL is used server-side by the API proxy
NEXT_PUBLIC_API_BASE_URL=http://localhost:8001

# Web App URL (for OAuth redirects)
# Set this to your production URL when deploying
# NEXT_PUBLIC_WEB_APP_URL=https://comfyrunner.com

# Download page – direct links to installer files (e.g. GitHub Releases or S3)
# NEXT_PUBLIC_DOWNLOAD_URL_WINDOWS=https://github.com/your-org/comfyrunner/releases/download/v1.0.0/comfyrunner-setup-1.0.0.exe
# NEXT_PUBLIC_DOWNLOAD_URL_MAC=https://...
# NEXT_PUBLIC_DOWNLOAD_URL_LINUX=https://...
```

**Important:** 
- Variables prefixed with `NEXT_PUBLIC_` are exposed to the browser
- `.env.local` is gitignored and won't be committed
- For production, set these in your hosting platform's environment variables
- **CORS Note:** All API calls go through Next.js API routes (`/api/auth/*`) which proxy to the backend, avoiding CORS issues

### 3. Run Development Server

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser.

## Tech Stack

- Next.js 14 (App Router)
- React 18
- Tailwind CSS
- TypeScript

## Pages

- `/` - Home page with hero section
- `/download` - Download page with OS detection
- `/pricing` - Pricing page with subscription tiers
- `/login` - Login page
- `/signup` - Signup page
