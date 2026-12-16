#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
// שכבת הקבצים בלבד. כל לוגיקת העימוד רצה ב-webview (dist/build-worker.js).
use std::{fs, path::{Component, Path, PathBuf}, process::Command, time::UNIX_EPOCH};
use tauri::{ipc::{InvokeBody, Request, Response}, Manager, State};

struct DataDir(PathBuf);
type Res<T> = Result<T, String>;
fn err<E: std::fmt::Display>(e: E) -> String { e.to_string() }

/// נתיב יחסי בתוך תיקיית הנתונים בלבד.
fn resolve(dir: &DataDir, rel: &str) -> Res<PathBuf> {
    let p = Path::new(rel);
    if !p.components().all(|c| matches!(c, Component::Normal(_))) || rel.contains(':') {
        return Err(format!("invalid path: {rel}"));
    }
    Ok(dir.0.join(p))
}

#[derive(serde::Serialize)]
#[serde(rename_all = "camelCase")]
struct Entry { name: String, size: u64, mtime_ms: u64 }

#[tauri::command]
fn ls(d: State<DataDir>, dir: String) -> Res<Vec<Entry>> {
    let mut out = vec![];
    for e in fs::read_dir(resolve(&d, &dir)?).map_err(err)? {
        let e = e.map_err(err)?;
        let m = e.metadata().map_err(err)?;
        if !m.is_file() { continue; }
        let t = m.modified().ok().and_then(|t| t.duration_since(UNIX_EPOCH).ok());
        out.push(Entry {
            name: e.file_name().to_string_lossy().into_owned(),
            size: m.len(),
            mtime_ms: t.map(|t| t.as_millis() as u64).unwrap_or(0),
        });
    }
    out.sort_by(|a, b| a.name.cmp(&b.name));
    Ok(out)
}

#[tauri::command]
async fn read(d: State<'_, DataDir>, path: String) -> Res<Response> {
    Ok(Response::new(fs::read(resolve(&d, &path)?).map_err(err)?))
}

#[tauri::command]
async fn write(d: State<'_, DataDir>, request: Request<'_>) -> Res<()> {
    let h = request.headers().get("path").ok_or("missing path")?.to_str().map_err(err)?;
    let rel = percent_encoding::percent_decode_str(h).decode_utf8().map_err(err)?.into_owned();
    let bytes: std::borrow::Cow<[u8]> = match request.body() {
        InvokeBody::Raw(b) => b.as_slice().into(),
        InvokeBody::Json(v) => serde_json::from_value::<Vec<u8>>(v.clone()).map_err(err)?.into(),
    };
    fs::write(resolve(&d, &rel)?, bytes).map_err(err)
}

#[tauri::command]
fn remove(d: State<DataDir>, path: String) -> Res<()> {
    fs::remove_file(resolve(&d, &path)?).map_err(err)
}

#[tauri::command]
fn rename(d: State<DataDir>, from: String, to: String) -> Res<()> {
    fs::rename(resolve(&d, &from)?, resolve(&d, &to)?).map_err(err)
}

#[tauri::command]
fn open_path(d: State<DataDir>, path: String) -> Res<()> {
    let p = resolve(&d, &path)?;
    let program = if cfg!(windows) { "explorer" } else if cfg!(target_os = "macos") { "open" } else { "xdg-open" };
    Command::new(program).arg(p).spawn().map(|_| ()).map_err(err)
}

#[tauri::command]
fn reveal(d: State<DataDir>, path: String) -> Res<()> {
    let p = resolve(&d, &path)?;
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        Command::new("explorer").raw_arg(format!("/select,\"{}\"", p.display())).spawn().map_err(err)?;
    }
    #[cfg(not(windows))]
    {
        Command::new("xdg-open").arg(p.parent().unwrap_or(&p)).spawn().map_err(err)?;
    }
    Ok(())
}

#[tauri::command]
fn desktop_copy(app: tauri::AppHandle, d: State<DataDir>, name: String) -> Res<String> {
    if name.contains(['/', '\\', ':']) { return Err(format!("invalid name: {name}")); }
    let dest = app.path().desktop_dir().map_err(err)?.join(name);
    fs::copy(d.0.join("book.pdf"), &dest).map_err(err)?;
    Ok(dest.display().to_string())
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _, _| {
            if let Some(w) = app.get_webview_window("main") {
                let _ = w.unminimize();
                let _ = w.set_focus();
            }
        }))
        .setup(|app| {
            let dir = match std::env::var_os("TORAHTYPESET_DATA_DIR") {
                Some(p) => PathBuf::from(p),
                None => app.path().document_dir()?.join("TorahTypeset"),
            };
            for sub in ["fonts", "input_docx"] { fs::create_dir_all(dir.join(sub))?; }
            app.manage(DataDir(dir));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![ls, read, write, remove, rename, open_path, reveal, desktop_copy])
        .run(tauri::generate_context!())
        .expect("error while running TorahTypeset");
}
