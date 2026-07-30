# Using Railway Backend with Local Electron App

## Setup Instructions

### 1. Create Environment File

Create a `.env.local` file in the root directory with your Railway backend URL:

```env
# Your Railway backend URL
VITE_API_BASE_URL=https://your-service-name.up.railway.app

# Workflow server (keep local)
VITE_WORKFLOW_BASE_URL=http://127.0.0.1:8000
```

**Important:** Replace `your-service-name.up.railway.app` with your actual Railway URL.

### 2. Update Railway Environment Variables

In Railway dashboard → your service → Variables, set these important variables:

**Required for Google OAuth:**
```
BACKEND_BASE_URL=https://your-railway-url.up.railway.app
```

**CORS Settings:**
```
CORS_ALLOW_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,null
```

Or if you want to allow all origins for development:
```
CORS_ALLOW_ORIGINS=*
```

**Important:** Replace `your-railway-url.up.railway.app` with your actual Railway URL.

### 3. Update Google OAuth Console

You **must** update your Google OAuth redirect URIs:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Navigate to **APIs & Services** → **Credentials**
3. Click on your OAuth 2.0 Client ID
4. Under **Authorized redirect URIs**, add:
   ```
   https://your-railway-url.up.railway.app/auth/google/callback
   ```
5. You can keep the localhost one for local development:
   ```
   http://localhost:8001/auth/google/callback
   ```
6. Click **Save**

**Note:** Google requires HTTPS for production redirect URIs, which Railway provides automatically.

### 4. Run Electron App Locally

Use the new script to run only the Electron app and workflow server (without local API server):

```bash
npm run dev:electron-only
```

This will:
- Start the Vite dev server (frontend)
- Start the Electron app
- Start the workflow server (local)
- **Skip** the local API server (uses Railway instead)

### 5. Alternative: Use Regular Dev Script

If you want to run everything locally (including API server), use:

```bash
npm run dev
```

## Testing

1. Open the Electron app
2. Try logging in or registering
3. Check the browser console (DevTools) for any API errors
4. Verify requests are going to your Railway URL (check Network tab)

## Troubleshooting

### CORS Errors

If you see CORS errors, make sure:
- Railway's `CORS_ALLOW_ORIGINS` includes `null`
- Your Railway URL is correct in `.env.local`

### Google OAuth Errors

If Google OAuth fails:
- **"redirect_uri_mismatch"**: Make sure you added the Railway callback URL to Google OAuth console:
  - `https://your-railway-url.up.railway.app/auth/google/callback`
- Verify `BACKEND_BASE_URL` is set correctly in Railway environment variables
- Check Railway logs for OAuth callback errors

### Connection Errors

- Verify your Railway service is running and accessible
- Check Railway logs for errors
- Test the Railway URL directly: `curl https://your-service-name.up.railway.app/health`

### Environment Variables Not Loading

- Make sure `.env.local` is in the root directory
- Restart the dev server after creating/updating `.env.local`
- Vite only loads `.env.local` in development mode
- For Railway: Make sure `BACKEND_BASE_URL` is set in Railway's environment variables