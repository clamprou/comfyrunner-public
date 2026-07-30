# Google OAuth Redirect URI Troubleshooting

## Error: redirect_uri_mismatch

This error means the redirect URI being sent to Google doesn't match what's registered in your Google OAuth Console.

## Step-by-Step Fix

### 1. Check What Redirect URI Your Backend Is Using

Visit this debug endpoint on your Railway server:
```
https://your-railway-url.up.railway.app/auth/google/debug
```

This will show you the exact redirect URI your backend is using. It should look like:
```json
{
  "backend_base_url": "https://your-railway-url.up.railway.app",
  "redirect_uri": "https://your-railway-url.up.railway.app/auth/google/callback",
  "message": "Add this exact redirect_uri to Google OAuth Console"
}
```

### 2. Verify Railway Environment Variable

In Railway dashboard → your service → Variables, check:
- **Variable name:** `BACKEND_BASE_URL`
- **Value:** `https://your-railway-url.up.railway.app` (NO trailing slash!)

**Common mistakes:**
- ❌ `https://your-railway-url.up.railway.app/` (trailing slash)
- ❌ `your-railway-url.up.railway.app` (missing https://)
- ❌ `http://your-railway-url.up.railway.app` (http instead of https)
- ✅ `https://your-railway-url.up.railway.app` (correct)

### 3. Update Google OAuth Console

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Navigate to **APIs & Services** → **Credentials**
3. Click on your OAuth 2.0 Client ID
4. Under **Authorized redirect URIs**, add the EXACT redirect URI from step 1:
   ```
   https://your-railway-url.up.railway.app/auth/google/callback
   ```
5. **Important:** The URI must match EXACTLY:
   - ✅ Use `https://` (not `http://`)
   - ✅ No trailing slash after `/callback`
   - ✅ Exact case (usually lowercase)
   - ✅ Exact path: `/auth/google/callback`
6. Click **Save**
7. Wait 1-2 minutes for changes to propagate

### 4. Test Again

After updating:
1. Wait 1-2 minutes for Google's changes to propagate
2. Try Google OAuth again from your Electron app
3. Check Railway logs if it still fails

## Common Issues

### Issue: BACKEND_BASE_URL not set in Railway
**Symptom:** Redirect URI shows `http://localhost:8001/auth/google/callback`
**Fix:** Set `BACKEND_BASE_URL` environment variable in Railway

### Issue: Trailing slash in BACKEND_BASE_URL
**Symptom:** Redirect URI shows `https://...app//auth/google/callback` (double slash)
**Fix:** Remove trailing slash from `BACKEND_BASE_URL` in Railway

### Issue: Wrong protocol (http vs https)
**Symptom:** Redirect URI uses `http://` but Railway uses `https://`
**Fix:** Use `https://` in `BACKEND_BASE_URL`

### Issue: URI not saved in Google Console
**Symptom:** Still getting mismatch error after adding URI
**Fix:** 
- Make sure you clicked "Save" in Google Console
- Wait 1-2 minutes for propagation
- Check for typos in the URI

## Verification Checklist

- [ ] `BACKEND_BASE_URL` is set in Railway (no trailing slash)
- [ ] Redirect URI in Google Console matches exactly what `/auth/google/debug` shows
- [ ] Using `https://` (not `http://`) in both places
- [ ] No trailing slash after `/callback` in Google Console
- [ ] Saved changes in Google Console
- [ ] Waited 1-2 minutes after saving

## Still Not Working?

1. Check Railway logs for the actual redirect URI being used
2. Copy the redirect URI from the error message (if shown)
3. Compare it character-by-character with what's in Google Console
4. Make sure there are no extra spaces or special characters
