//! `cargo xtask licences OUT`: the licence texts of every library the app and the plugin are built from, in one file for the
//! packages (their licences ask for it). Read from cargo's own list of both workspaces and the sources cargo unpacked.

use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet};
use std::error::Error;
use std::path::Path;
use std::process::Command;

const NAMES: [&str; 5] = ["licen", "copying", "unlicense", "notice", "copyright"];
/// Fewer would mean that cargo's list is not complete.
const LEAST: usize = 100;

/// The system this runs on, as rustc names it: a package holds that system's libraries only.
fn host() -> Result<String, Box<dyn Error>> {
    let out = Command::new("rustc").arg("-vV").output()?;
    let text = String::from_utf8_lossy(&out.stdout);
    Ok(text.lines().find_map(|l| l.strip_prefix("host: ")).ok_or("rustc -vV names no host")?.to_string())
}

fn packages(folder: &Path, host: &str) -> Result<Vec<Value>, Box<dyn Error>> {
    let out = Command::new("cargo").args(["metadata", "--format-version", "1", "--locked", "--filter-platform", host]).current_dir(folder).output()?;
    if !out.status.success() {
        return Err(format!("cargo metadata in {}: {}", folder.display(), String::from_utf8_lossy(&out.stderr)).into());
    }
    let all: Value = serde_json::from_slice(&out.stdout)?;
    Ok(all["packages"].as_array().cloned().unwrap_or_default())
}

fn texts(manifest: &str) -> Result<Vec<String>, Box<dyn Error>> {
    let folder = Path::new(manifest).parent().ok_or("a manifest without a folder")?;
    let mut files: Vec<_> = std::fs::read_dir(folder)?.collect::<Result<Vec<_>, _>>()?.into_iter().map(|f| f.path()).filter(|f| f.is_file()).collect();
    files.sort();
    let named = files.iter().filter(|f| f.file_name().is_some_and(|n| NAMES.iter().any(|s| n.to_string_lossy().to_lowercase().starts_with(s))));
    named.map(|f| Ok(String::from_utf8_lossy(&std::fs::read(f)?).replace("\r\n", "\n").trim().to_string())).collect()
}

pub fn write(plugin: &Path, out: &Path) -> Result<(), Box<dyn Error>> {
    let app = plugin.join("../..");
    let host = host()?;
    let mut list = BTreeMap::new();
    let mut by_text: BTreeMap<String, BTreeSet<String>> = BTreeMap::new();
    for p in packages(&app, &host)?.into_iter().chain(packages(plugin, &host)?) {
        let s = |k: &str| p[k].as_str().unwrap_or_default().to_string();
        let (name, manifest) = (s("name"), s("manifest_path"));
        if p["source"].is_null() && !manifest.contains("third_party") {
            continue; // ours
        }
        let licence = if s("license").is_empty() { "see its text below".into() } else { s("license") };
        for t in texts(&manifest)? {
            by_text.entry(t).or_default().insert(name.clone());
        }
        list.insert(format!("{name} {}", s("version")), licence);
    }
    if list.len() < LEAST {
        return Err(format!("only {} libraries found", list.len()).into());
    }
    let mut doc = String::from("Wishes (app and plugin): AGPL-3.0-or-later, https://github.com/w0ts/dn2-wishes\n\nBuilt from these libraries:\n\n");
    list.iter().for_each(|(p, l)| doc += &format!("  {p}: {l}\n"));
    let mut blocks: Vec<_> = by_text.iter().map(|(t, n)| (n.iter().cloned().collect::<Vec<_>>().join(", "), t)).collect();
    blocks.sort();
    blocks.iter().for_each(|(n, t)| doc += &format!("\n{}\n{n}\n\n{t}\n", "-".repeat(100)));
    std::fs::write(out, doc)?;
    println!("{}: {} libraries, {} texts", out.display(), list.len(), blocks.len());
    Ok(())
}
