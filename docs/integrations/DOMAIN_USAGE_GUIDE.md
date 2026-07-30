# Domain Usage Guide: Multiple Services on One Domain

## Can You Use One Domain for Everything?

**Yes!** You can use a single domain for multiple purposes. Here's how:

---

## Example Setup

Let's say you buy `comfyrunner.com`. You can use it for:

### 1. Main Website (Marketing & Downloads)
- **URL:** `https://www.comfyrunner.com` or `https://comfyrunner.com`
- **Purpose:** Marketing site, app downloads, documentation
- **Hosting:** Vercel, Netlify, Railway, or any web host

### 2. Email Sending (Resend)
- **Email Address:** `noreply@comfyrunner.com` or `hello@comfyrunner.com`
- **Purpose:** Send confirmation emails, transactional emails
- **Service:** Resend (just needs DNS records)

### 3. API Backend (Optional)
- **URL:** `https://api.comfyrunner.com`
- **Purpose:** Your Railway backend API
- **Service:** Railway (with custom domain)

### 4. Other Services
- **Subdomains:** `docs.comfyrunner.com`, `status.comfyrunner.com`, etc.
- **Each can point to different services**

---

## How It Works

### DNS Records Explained

Your domain's DNS records tell the internet where different services are located:

```
comfyrunner.com (root domain)
├── A Record → Points to your website server IP
├── CNAME Record → Points www.comfyrunner.com to your website
├── MX Record → Points email to Resend's servers (for sending)
├── TXT Records → Email authentication (SPF, DKIM, DMARC)
└── Subdomains:
    ├── api.comfyrunner.com → Points to Railway backend
    ├── docs.comfyrunner.com → Points to documentation site
    └── mail.comfyrunner.com → Points to email service
```

**Key Point:** Each service uses different DNS record types, so they don't conflict!

---

## Setting Up Your Domain

### Step 1: Buy a Domain

Purchase from:
- **Cloudflare** (recommended - includes free DNS)
- **Namecheap**
- **GoDaddy**
- **Google Domains**
- Cost: ~$10-15/year

### Step 2: Configure for Multiple Services

#### A. Main Website Setup

**If using Vercel/Netlify:**
1. Add domain in Vercel/Netlify dashboard
2. They'll provide DNS records (usually CNAME)
3. Add those records to your domain's DNS

**If using Railway:**
1. Add custom domain in Railway
2. Add the DNS records Railway provides

#### B. Email Setup (Resend)

1. Go to Resend → **Domains** → **Add Domain**
2. Enter: `comfyrunner.com` (your domain)
3. Resend shows DNS records to add:
   - **TXT** records (DKIM, SPF)
   - **MX** records (for sending)
4. Add these to your domain's DNS
5. Verify in Resend

**Important:** These DNS records are **separate** from your website records - they don't conflict!

#### C. API Backend (Optional)

1. In Railway, add custom domain: `api.comfyrunner.com`
2. Railway provides DNS records (CNAME)
3. Add to your domain's DNS

---

## Example DNS Configuration

Here's what your DNS might look like:

```
Type    Name              Content/Value                    Purpose
─────────────────────────────────────────────────────────────────
A       @                 192.0.2.1                       Main website
CNAME   www                cname.vercel-dns.com            Website www
CNAME   api                your-service.up.railway.app  API backend
TXT     @                  v=spf1 include:resend.com ~all  Email (SPF)
TXT     _resend            (long string)                   Email (DKIM)
MX      @                  inbound-smtp.eu-west-1...      Email (MX)
```

All these records can coexist on the same domain!

---

## Benefits of Using One Domain

✅ **Professional:** Everything under one brand (`comfyrunner.com`)  
✅ **Cost-effective:** One domain for everything  
✅ **Flexible:** Easy to add more services later  
✅ **SEO-friendly:** All links point to your main domain  
✅ **Brand consistency:** Users see your domain everywhere  

---

## Common Domain Structure

```
comfyrunner.com                    → Main marketing website
www.comfyrunner.com                → Main website (redirects to comfyrunner.com)
api.comfyrunner.com                → Backend API (Railway)
noreply@comfyrunner.com            → Email sending (Resend)
hello@comfyrunner.com              → Contact email
docs.comfyrunner.com               → Documentation (optional)
status.comfyrunner.com             → Status page (optional)
```

---

## Step-by-Step: Setting Up Everything

### 1. Buy Domain
- Purchase `comfyrunner.com` (or your preferred name)
- Get DNS access from registrar

### 2. Set Up Website
- Deploy to Vercel/Netlify/Railway
- Add domain in their dashboard
- Add DNS records they provide

### 3. Set Up Email (Resend)
- Add domain in Resend
- Add Resend's DNS records (TXT, MX)
- Verify domain

### 4. Set Up API (Optional)
- Add custom domain in Railway: `api.comfyrunner.com`
- Add Railway's DNS records (CNAME)
- Update `BACKEND_BASE_URL` in Railway

### 5. Update Configuration

**Railway Environment Variables:**
```
EMAIL_FROM_ADDRESS=noreply@comfyrunner.com
BACKEND_BASE_URL=https://api.comfyrunner.com  (or keep Railway subdomain)
```

**Frontend `.env.local`:**
```
VITE_API_BASE_URL=https://api.comfyrunner.com  (or Railway subdomain)
```

---

## Important Notes

### DNS Record Limits
- Most DNS providers allow **unlimited records**
- Different record types don't conflict
- You can have multiple TXT, MX, CNAME records

### Subdomains
- Each subdomain (api, www, docs) is separate
- Can point to different services
- No limit on number of subdomains

### Email vs Website
- **Website:** Uses A or CNAME records
- **Email:** Uses MX and TXT records
- **They don't interfere with each other!**

---

## Quick Answer

**Yes, you can use one domain for:**
- ✅ Your marketing website
- ✅ Email sending (Resend)
- ✅ API backend
- ✅ Documentation
- ✅ Any other services

**They all work together on the same domain!**

---

## Recommendation

1. **Buy one domain** (e.g., `comfyrunner.com`)
2. **Use it for everything:**
   - Main site: `comfyrunner.com`
   - Email: `noreply@comfyrunner.com`
   - API: `api.comfyrunner.com` (optional)
3. **Add all DNS records** - they won't conflict
4. **One domain, multiple services** ✅

This is the standard approach and what most companies do!
