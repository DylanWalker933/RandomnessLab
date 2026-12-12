#![windows_subsystem = "windows"]
use serde_json::Value;
use std::{
    io::{BufRead, BufReader, Write},
    os::windows::process::CommandExt,
    process::{ChildStdin, Command, Stdio},
    sync::Mutex,
};
use tauri::{Emitter, Manager};

struct Engine(Mutex<Option<ChildStdin>>);

#[tauri::command]
fn send(app: tauri::AppHandle, state: tauri::State<Engine>, request: Value) -> Result<(), String> {
    let mut lock = state.0.lock().map_err(|e| e.to_string())?;
    if lock.is_none() {
        let root = app.path().resource_dir().map_err(|e| e.to_string())?;
        let version = app.package_info().version.to_string();
        let mut child = Command::new(root.join("engine/lab-engine.exe"))
            .env("RNGLAB_VERSION", version)
            .creation_flags(0x08000000)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .map_err(|e| e.to_string())?;
        *lock = child.stdin.take();
        let output = child.stdout.take().unwrap();
        std::thread::spawn(move || {
            for line in BufReader::new(output).lines().map_while(Result::ok) {
                if let Ok(message) = serde_json::from_str::<Value>(&line) {
                    let _ = app.emit("lab", message);
                }
            }
            let _ = child.wait();
            if let Ok(mut guard) = app.state::<Engine>().0.lock() {
                *guard = None;
            };
            let _ = app.emit("lab", serde_json::json!({"event":"offline"}));
        });
    }
    writeln!(lock.as_mut().unwrap(), "{}", request).map_err(|e| e.to_string())
}

fn main() {
    let context = tauri::generate_context!();
    let mut args = std::env::args_os().skip(1);
    if args.next().as_deref() == Some(std::ffi::OsStr::new("--batch")) {
        let exe = std::env::current_exe().expect("executable path");
        let code = Command::new(exe.parent().unwrap().join("engine/lab-engine.exe"))
            .env("RNGLAB_VERSION", context.package_info().version.to_string())
            .arg("--batch")
            .args(args)
            .creation_flags(0x08000000)
            .status()
            .ok()
            .and_then(|s| s.code())
            .unwrap_or(1);
        std::process::exit(code);
    }
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .manage(Engine(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![send])
        .run(context)
        .expect("desktop");
}
