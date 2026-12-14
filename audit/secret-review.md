# סקירת סודות — שמות ומיקומים בלבד (ללא ערכים)

נבדקו 11 קומיטים בכל הענפים; נסרקו 702 קבצי טקסט ייחודיים (למעט `miktex/` ו-`node_modules/`).

## התאמות חשודות

| קומיט (ראשון) | קובץ | שורה | תבנית | אורך ההתאמה (תווים) | ענפים שבהם הקובץ באותה גרסה |
|---|---|---|---|---|---|
| 6a331330 | `config.json` | 73 | secret_assignment | 64 | main+2.0.0RED |
| 6a331330 | `config.json` | 73 | json_credential_field | 71 | main+2.0.0RED |
| 6a331330 | `config.personal.bak.json` | 29 | secret_assignment | 64 | main+2.0.0RED |
| 6a331330 | `config.personal.bak.json` | 29 | json_credential_field | 71 | main+2.0.0RED |
| 6a331330 | `red-engine/model/kinds.js` | 22 | secret_assignment | 20 | 2.0.0RED |
| 99fecd93 | `config.json` | 24 | secret_assignment | 64 | 2 |
| 99fecd93 | `config.json` | 24 | json_credential_field | 71 | 2 |

**ממצא:** שדה `geminiApiKey` בקובצי התצורה מכיל ערך שאינו ריק, בטקסט גלוי, בריפו ציבורי. הערך אינו מופיע במסמך זה. יש לשלול/להחליף את המפתח אצל הספק, להסירו מהקבצים במעקב ב-`2.0.0RED`, ולהעביר את השימוש למשתנה הסביבה `GEMINI_API_KEY` בלבד. ההיסטוריה של `main` ו-`2` אינה ניתנת לשינוי לפי התכנית, ולכן החשיפה בהיסטוריה נשארת עד להחלפת המפתח.

## הפניות למשתני סביבה (שם המשתנה בלבד)

| משתנה | היכן מופיע |
|---|---|
| `GEMINI_API_KEY` | `build.js`, `build.js.bak`, `build.js.bak2`, `build.js.bak3`, `build.js.bak4`, `build.js.bak5`, `build.js.bak6` |
| `PATH` | `build.js`, `build.js.bak2`, `build.js.bak3`, `build.js.bak4`, `build.js.bak5`, `build.js.bak6` |
| `RED_UNIFIED_IMUD` | `red-engine/core/pipeline.js` |
| `USERPROFILE` | `ui-server.js` |
