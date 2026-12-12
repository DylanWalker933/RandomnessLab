#![windows_subsystem = "windows"]
use serde_json::Value;
use std::{io::{BufRead,BufReader,Write},process::{Command,Stdio,ChildStdin},sync::Mutex,os::windows::process::CommandExt};
use tauri::{Manager,Emitter};

struct Engine(Mutex<Option<ChildStdin>>);

#[tauri::command]
fn send(app: tauri::AppHandle, state: tauri::State<Engine>, request: Value) -> Result<(), String> {
    let mut lock = state.0.lock().map_err(|e| e.to_string())?;
    if lock.is_none() {
        let root = app.path().resource_dir().map_err(|e| e.to_string())?;
        let version = app.package_info().version.to_string();
        let mut child = Command::new(root.join("engine/lab-engine.exe"))
            .env("RNGLAB_VERSION",version)
            .creation_flags(0x08000000).stdin(Stdio::piped()).stdout(Stdio::piped())
            .spawn().map_err(|e| e.to_string())?;
        *lock = child.stdin.take();
        let output = child.stdout.take().unwrap();
        std::thread::spawn(move || {
            for line in BufReader::new(output).lines().map_while(Result::ok) {
                if let Ok(message) = serde_json::from_str::<Value>(&line) {
                    let _ = app.emit("lab",message);
                }
            }
            let _ = child.wait();
            if let Ok(mut guard) = app.state::<Engine>().0.lock() { *guard = None; };
            let _ = app.emit("lab",serde_json::json!({"event":"offline"}));
        });
    }
    writeln!(lock.as_mut().unwrap(),"{}",request).map_err(|e|e.to_string())
}

fn main() {
    tauri::Builder::default().plugin(tauri_plugin_dialog::init()).manage(Engine(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![send])
        .run(tauri::generate_context!()).expect("desktop");
}
