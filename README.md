# ענן Klasa Magic — V1/V2/V3/V4/R5

ארכיטקטורה: אפליקציה ← Cloudflare Worker (מתווך, שומר מפתחות) ← RunPod Serverless (GPU, LaMa ברזולוציה מלאה של החיתוך).

## מה כבר מוכן (לא צריך לגעת)
- `worker/` — handler + Dockerfile. LaMa נטען לתוך ה-image, אין הורדה בהתנעה.
- `proxy/` — Cloudflare Worker עם `/erase`, `/health`, בדיקת טוקן ומגבלה יומית אופציונלית.
- `.github/workflows/build-worker.yml` — בונה ודוחף את ה-image ל-GHCR בכל שינוי ב-`worker/`.
- `deploy.sh` — סקריפט הקמה אינטראקטיבי: שואל את הפרטים, פורס את ה-Proxy, מגדיר סודות, בודק `/health`.
- האפליקציה (V32+) כבר מחוברת: הגדרות → "ענן Klasa" → כתובת + טוקן.

## מה נשאר לך (חשבונות ותשלום בלבד, ~15 דקות)
1. **GitHub** (חינם): צור repo, דחוף את תיקיית `cloud/` אליו, הרץ את ה-workflow
   "Build Klasa Cloud worker image", והפוך את חבילת GHCR לציבורית
   (Packages → klasa-cloud → Package settings → Change visibility → Public).
   שם ה-image: `ghcr.io/<github-user>/klasa-cloud:latest`
2. **RunPod** (runpod.io): פתח חשבון, טען קרדיט $10 (אשראי/PayPal).
   Serverless → New Endpoint → ה-image מהשלב הקודם, GPU 24GB, Max Workers 2, Idle Timeout 5s.
   שמור את ה-Endpoint ID וצור API Key (Settings → API Keys).
3. **Cloudflare** (חינם): פתח חשבון. במחשב עם Node.js הרץ מתוך תיקיית `cloud/`:
   `./deploy.sh` — הוא יבקש Endpoint ID + מפתח RunPod, ייצר טוקן, יפרוס ויבדוק.
   (הפעם הראשונה wrangler יפתח דפדפן לאישור החשבון.)
4. **באפליקציה**: הגדרות → "ענן Klasa" → הדבק את כתובת ה-Proxy והטוקן → שמור.
   בחר מנוע V1/V2/V3/V4/R5 ומחק. בלי כתובת — הכול נשאר Gemini/מקומי כמו קודם.

## בדיקה מהירה
`curl https://klasa-cloud.<account>.workers.dev/health`
אמור להחזיר `{"ok":true,...}` עם כל השדות `true`.

## עלות
GPU 24GB ב-RunPod Serverless: ~$0.75/שעה, מחויב לפי שנייה, אפס כשאין שימוש.
מחיקה חמה 3–8 שניות = 0.06–0.17 סנט. התנעה קרה: 20–60 שניות פעם ראשונה אחרי שקט.
$10 קרדיט ≈ אלפי מחיקות.

## הערות
- SDXL להחלפה לפי פרומפט (V1/V4): הסר הערות ב-`worker/requirements.txt` והגדר `KLASA_SDXL=1` ב-endpoint. מגדיל image והתנעה.
- מגבלה יומית: צור KV בשם RATE (`wrangler kv namespace create RATE` בתוך `proxy/`) והסר הערות ב-`proxy/wrangler.toml`.
- הטוקן באפליקציה הוא לא סוד אמיתי (אפשר לחלץ מ-APK) — לכן המגבלה היומית. למכירה אמיתית: אימות רכישה מול Google Play ב-Proxy.
