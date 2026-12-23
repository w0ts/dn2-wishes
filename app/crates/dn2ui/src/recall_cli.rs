// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--recall-copy FILE` and `--recall-load FILE --yes`: one copy or load through dn2d without a window, with times.
//! dn2d does both on stock and on Wishes 2.0, not on Wishes 1.1.x unless `$DN2_RECALL` allows it (`dn2d::recall::Allow`).
//! A copy made on Wishes never loads on stock.

use dn2d::recall::News;
use dn2d::{Client, ClientEvent};
use std::path::Path;
use std::time::{Duration, Instant};

/// A DN2 that asks its question may wait for a person.
const LIMIT: Duration = Duration::from_secs(300);

fn run(ask: impl FnOnce(&Client) -> Result<(), String>) -> Result<News, String> {
    let c = Client::connect(crate::link::dn2d_options("dn2app recall")).map_err(crate::link::dn2d_error)?;
    let events = c.take_events().ok_or("dn2d gave no events")?;
    println!("DN2: {}", c.device().ok_or("no DN2 on USB in OVERBRIDGE mode")?);
    let t0 = Instant::now();
    ask(&c)?;
    while let Some(left) = LIMIT.checked_sub(t0.elapsed()) {
        match events.recv_timeout(left) {
            Ok(ClientEvent::Recall { mine: true, news }) => {
                println!("{:7.2} s  {news:?}", t0.elapsed().as_secs_f64());
                if !matches!(news, News::Copying | News::Loading | News::Asking) {
                    return Ok(news);
                }
            }
            Ok(ClientEvent::Lost(why)) => return Err(why),
            Ok(ClientEvent::Reconnected | ClientEvent::Device(None)) => return Err("the DN2 or dn2d went away".into()),
            Ok(_) => {}
            Err(_) => break,
        }
    }
    let _ = c.recall_cancel();
    Err(format!("no end after {} s: stopped", LIMIT.as_secs()))
}

/// `after_load`: as the plugin copies after a load (`Client::recall_copy_for`).
pub fn copy(to: &str, after_load: bool) -> Result<(), String> {
    if Path::new(to).exists() {
        return Err(format!("{to} exists"));
    }
    let News::Copied { file } = run(|c| c.recall_copy_for(None, after_load))? else { return Err("no copy".into()) };
    let p = obclient::recall::Project::from_inner(std::fs::read(file).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
    std::fs::write(to, p.inner()).map_err(|e| format!("{to}: {e}"))?;
    let trailers: Vec<String> = p.trailers().iter().map(|(m, d)| format!("{m:08x}: {} B, starts {:?}", d.len(), String::from_utf8_lossy(&d[..d.len().min(4)]))).collect();
    println!("\"{}\": {} B packed once, made on {:?}, trailers {trailers:?}, kept in {to}", p.name(), p.inner().len(), p.made());
    Ok(())
}

pub fn load(from: &str, yes: bool) -> Result<(), String> {
    if !yes {
        return Err("--recall-load replaces the project on the DN2: add --yes".into());
    }
    let from = std::fs::canonicalize(from).map_err(|e| format!("{from}: {e}"))?;
    match run(|c| c.recall_load(&from, true))? {
        News::Loaded { same: true, .. } => Ok(()),
        other => Err(format!("not loaded as it was sent: {other:?}")),
    }
}

fn read(f: &str) -> Result<obclient::recall::Project, String> {
    let inner = std::fs::read(f).map_err(|e| format!("{f}: {e}"))?;
    obclient::recall::Project::from_inner(inner).map_err(|e| format!("{f}: {e}"))
}

/// `--recall-diff A B`: every image byte where two kept projects differ, grouped by field and decoded
/// (`obclient::recall_same::describe_image`), then our data behind the image. No connection.
pub fn diff(a: &str, b: &str) -> Result<(), String> {
    let (pa, pb) = (read(a)?, read(b)?);
    let fields = differences(&pa, &pb);
    println!("\"{}\" ({a}) and \"{}\" ({b}): {} field(s) differ; our data behind it {}", pa.name(), pb.name(), fields.len(), if pa.trailers() == pb.trailers() { "is the same" } else { "differs" });
    fields.iter().for_each(|f| println!("  {f}"));
    for ((ta, da), (tb, db)) in pa.trailers().iter().zip(pb.trailers().iter()) {
        let off: Vec<usize> = (0..da.len().max(db.len())).filter(|&i| da.get(i) != db.get(i)).collect();
        if !off.is_empty() {
            println!("  our data {ta:08x} {} B, {tb:08x} {} B: {} bytes differ, at {:?}", da.len(), db.len(), off.len(), &off[..off.len().min(40)]);
        }
    }
    Ok(())
}

/// The differing image bytes, one line per run of bytes in the same field: where, then A's and B's bytes.
pub fn differences(a: &obclient::recall::Project, b: &obclient::recall::Project) -> Vec<String> {
    let (ia, ib) = (a.image(), b.image());
    let field = |i: usize| obclient::recall_same::describe_image(i).split_once(": ").map(|(_, w)| field_of(w)).unwrap_or_default();
    let mut out: Vec<(usize, usize, String)> = vec![];
    for i in (0..ia.len().max(ib.len())).filter(|&i| ia.get(i) != ib.get(i)) {
        let f = field(i);
        match out.last_mut() {
            Some((_, end, last)) if *end + 1 == i && *last == f => *end = i,
            _ => out.push((i, i, f)),
        }
    }
    out.into_iter()
        .map(|(s, e, _)| {
            let hex = |img: &[u8]| img.get(s..=e).map_or("-".into(), |b| b.iter().map(|x| format!("{x:02x}")).collect::<String>());
            format!("{}..+{}: {} -> {}", obclient::recall_same::describe_image(s), e - s + 1, hex(ia), hex(ib))
        })
        .collect()
}

/// A field's name without the byte number, so that neighbouring bytes of one field group together.
fn field_of(what: &str) -> String {
    match what.find(" byte ") {
        Some(n) => {
            let rest = &what[n + 6..];
            let tail = rest.find(' ').map_or("", |m| &rest[m..]);
            format!("{}{tail}", &what[..n])
        }
        None => what.to_string(),
    }
}

/// `--recall-verify F --yes`: Total Recall checked on the whole image. The DN2's project is copied (before), F is
/// loaded, and the DN2 is copied again (after). Prints what the load had to change (F against before) and every field
/// where the DN2 does not hold F afterwards, decoded. The copies are kept next to F. Fails when a compared field differs.
pub fn verify(from: &str, yes: bool) -> Result<(), String> {
    if !yes {
        return Err("--recall-verify replaces the project on the DN2 with F: add --yes".into());
    }
    let stamp = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_err(|e| e.to_string())?.as_secs();
    let (before, after) = (format!("{from}.before-{stamp}"), format!("{from}.after-{stamp}"));
    let target = read(from)?;
    copy(&before, false)?;
    let changed = differences(&target, &read(&before)?);
    println!("before the load, {} field(s) differ from {from}", changed.len());
    changed.iter().for_each(|f| println!("  {f}"));
    if let Err(e) = load(from, true) {
        println!("load: {e}");
    }
    copy(&after, false)?;
    let left = differences(&target, &read(&after)?);
    let compared: Vec<&String> = left.iter().filter(|f| !f.contains("not compared") && !f.contains("project tempo")).collect();
    println!("after the load, {} field(s) differ from {from} ({} compared):", left.len(), compared.len());
    left.iter().for_each(|f| println!("  {f}"));
    if compared.is_empty() {
        println!("PASS the DN2 holds {from}");
        Ok(())
    } else {
        Err(format!("FAIL {} compared field(s) differ after the load; kept {before} and {after}", compared.len()))
    }
}

#[cfg(test)]
mod tests {
    use super::field_of;

    #[test]
    fn bytes_of_one_field_group_together() {
        assert_eq!(field_of("kit 0 track 1 sound byte 94 (machine slot 25)"), "kit 0 track 1 sound (machine slot 25)");
        assert_eq!(field_of("kit 0 track 1 sound byte 95 (machine slot 25)"), field_of("kit 0 track 1 sound byte 94 (machine slot 25)"));
        assert_ne!(field_of("kit 0 track 1 sound byte 96 (machine slot 26)"), field_of("kit 0 track 1 sound byte 94 (machine slot 25)"));
        assert_eq!(field_of("pattern 2 lock record 1 byte 3"), "pattern 2 lock record 1");
        assert_eq!(field_of("project header"), "project header");
    }
}
