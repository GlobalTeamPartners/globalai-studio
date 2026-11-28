# GlobalAI Studio (Render Web App + Telegram Integration)

Unified multi-model AI workstation (Images & 4x HD Upscale, Video & Reels Director, Studio Audio/TTS & Music Synth, AI Chat & XML Agents, Commercial PDF Export), Google Email + OAuth Sign-In, Personal Gemini BYOK Key Vault, and 2-Sided Viral Referral Token Economy.

## Deploy on Render
- `render.yaml` included (`uvicorn app:app --host 0.0.0.0 --port $PORT`, health check `/health`).
- Set private environment variables in Render Dashboard:
  - `GEMINI_API_KEY` — optional fallback server API key
  - `GOOGLE_CLIENT_ID` — Google OAuth 2.0 Web Client ID (enables Sign in with Google button)
  - `TELEGRAM_BOT_USERNAME` — default `unitybusinessbot`
