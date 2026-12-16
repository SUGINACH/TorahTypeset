# TorahTypeset — אפליקציית Windows (Tauri 2)

בלי Node, בלי שרת ובלי פורט. אותו `index.html`, אותו `build.js`, אותו `red-engine`.

## איך זה בנוי

| לפני | עכשיו |
|---|---|
| `ui-server.js` (HTTP על 4173) | `src/bridge.js` — אותם נתיבי `/api/*`, מעל פקודות Tauri |
| `node build.js` (תהליך בן) | `build-worker.js` — אותו קוד בדיוק, ארוז ב-esbuild ורץ ב-Web Worker |
| `fs` של Node | `src/shims/fs.js` + פקודות קבצים ב-`src-tauri/src/main.rs` |
| תיקיית התוכנה | `Documents\TorahTypeset` (קלט, גופנים, הגדרות, מטמונים, `book.pdf`) |

קבצי המקור בשורש לא משתנים. `scripts/build-web.mjs` מייצר מהם את `dist/` בזמן הבנייה.

## בניית המתקין

### דרך א: GitHub Actions (לא צריך להתקין כלום)
push לריפו ← לשונית Actions ← `Windows installer (Tauri)` ← בסיום מורידים את
`TorahTypeset-Windows-Setup` מתחתית עמוד הריצה.

### דרך ב: מקומית על Windows
דרישות: Node 20+, Rust (https://rustup.rs), Visual Studio Build Tools עם "Desktop development with C++".

```
cd desktop
npm ci
npm run build
```

המתקין ייווצר ב-`desktop\src-tauri\target\release\bundle\nsis\`. לפיתוח: `npm run dev`.

## העברת נתונים מההתקנה הישנה
להעתיק ל-`Documents\TorahTypeset` את: `input_docx\`, `fonts\`, `config.json`,
`book-plan.json`, `style-profiles.json`, `proofread-cache.json`, `section-notes-cache.json`.

## תחזוקה
- שינוי ב-`red-engine` / `build.js` / `index.html`: פשוט לבנות מחדש.
- endpoint חדש ב-`ui-server.js`: צריך להוסיף גם ל-`routes` ב-`src/bridge.js`.
- מודול Node חדש במנוע: צריך shim ב-`src/shims/`.
- `build-web.mjs` נכשל בכוונה אם אחת משלוש נקודות החיבור לקוד המקור זזה.
