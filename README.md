# USA Viral Facebook Photo Auto-Publisher Bot (100% Free Stack)

Daily automated USA-targeted viral Facebook photo post generator & publisher using:
- **Ideas & Captions**: Google Gemini API (`GEMINI_API_KEY`) with automatic Groq API (`GROQ_API_KEY`) fallback + built-in USA viral niche pool.
- **Images**: Cloudflare Workers AI (`@cf/black-forest-labs/flux-1-schnell`) + Pillow 4:5 (`1080x1350`) Split-Screen ("1 vs 2") Studio Compositor.
- **Publishing**: Buffer GraphQL API (`https://api.buffer.com`) — **strictly locked to Facebook ONLY** (ignores Pinterest, Instagram, etc.).
- **Schedule**: Automatically runs **1 post per day at 15:00 UTC** (**10:00 AM EST / 9:00 AM CST** USA Morning Peak = **8:30 PM Sri Lanka Time**).

---

## Quick Setup (GitHub Actions)

1. **Create a new GitHub Repository** (Public repo recommended so GitHub Raw image hosting works 100% free without ImgBB; if Private, add `IMGBB_API_KEY`).
2. **Upload all files** from this ZIP into the root of your repository (keep `.github/workflows/daily_usa_fb_post.yml` inside `.github/workflows/`).
3. Go to **Settings -> Secrets and variables -> Actions -> New repository secret** and add:

| Secret Name | Required? | Purpose |
| --- | --- | --- |
| `BUFFER_API_KEY` | **Required** | Your Buffer API key (`publish.buffer.com/settings/api`) |
| `CLOUDFLARE_ACCOUNT_ID` | **Required** | Cloudflare Account ID for Workers AI |
| `CLOUDFLARE_API_TOKEN` | **Required** | Cloudflare Workers AI API token |
| `GEMINI_API_KEY` | Recommended | Google AI Studio key (supports comma-separated multiple keys for rotation) |
| `GROQ_API_KEY` | Recommended | Free Groq API key (automatic fallback if Gemini hits quota) |
| `BUFFER_FACEBOOK_CHANNEL_ID` | Optional | Specific Facebook Page channel ID if multiple Facebook Pages are connected |
| `IMGBB_API_KEY` | Optional | Required only if your GitHub repository is **Private** |

4. Go to **Actions -> Daily USA Viral Facebook Photo Post -> Run workflow**:
   - First, test with **`list_channels = true`** to verify your Facebook Page is detected.
   - Then run with **`list_channels = false`** to generate and publish your first USA viral photo post!
