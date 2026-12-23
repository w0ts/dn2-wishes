// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--wedit ...`: command 90 WISHES EDIT from the command line, for the live test with wishes (one request at a time,
//! over the Wishes MIDI link; no LIVE ON is sent: 90 needs none).
//! - `--wedit read T`: READ track T (1..16, or `active`), retried while the DN2 answers 5 (snapshot being made).
//! - `--wedit set T AREA ITEM VALUE [GEN]`: one SET (GEN: the track's or kit's generation; default no check), then a
//!   READ that shows how its ticket ended and the item's value.
//! - `--wedit notices SECONDS`: NOTICES on for that lease (0 = off).
//! - `--wedit effects T`: every INSERT type with each of its knobs, every FX 1/3 swap and every send FX TYPE, set as the
//!   app's cells set them and read back; then everything as it was.
//! - `--wedit hand T`: two FILTER 2 knobs of track T turned as in the app's window (its own MIDI thread and edit client, 60
//!   changes a second, READs in between), each checked on the DN2 and put back.
//! - `--wedit pace T [N]`: how long the DN2 takes to answer N READs of track T (default 1000); read-only.
//! Each takes `--port NAME` like the other MIDI tools.

use std::thread::sleep;
use std::time::Duration;
use wishmidi::wedit::{Area, FxSlot, InsertField, KitItem, NoticesAck, Reason, SetAck, Status, ACTIVE_TRACK, NO_GEN_CHECK};
use wishmidi::{LiveRequest, LiveWire, PushWire, Seq, WeditItem, WeditState, WishesLink};

/// Runs and exits when the arguments ask for `--wedit`; returns otherwise.
pub fn run_if_asked(args: &[String]) {
    if args.first().map(String::as_str) != Some("--wedit") {
        return;
    }
    let r = match args.get(1).map(String::as_str) {
        Some("read") => read_cmd(args),
        Some("set") => set_cmd(args),
        Some("notices") => notices_cmd(args),
        Some("drag") => drag_cmd(args),
        Some("effects") => effects_cmd(args),
        Some("hand") => hand_cmd(args),
        Some("pace") => pace_cmd(args),
        _ => Err("--wedit read T | set T AREA ITEM VALUE [GEN] | notices SECONDS".into()),
    };
    match r {
        Ok(()) => std::process::exit(0),
        Err(e) => {
            eprintln!("error: {e}");
            std::process::exit(1);
        }
    }
}

fn open(args: &[String]) -> Result<WishesLink, String> {
    let l = match args.iter().position(|a| a == "--port").and_then(|i| args.get(i + 1)) {
        Some(p) => WishesLink::open_named(p),
        None => WishesLink::open(),
    }
    .map_err(|e| e.to_string())?;
    println!("MIDI port: {}", l.port_name());
    Ok(l)
}

/// "1".."16" -> 0..15, "active" -> 255.
fn parse_track(s: Option<&String>) -> Result<u8, String> {
    match s.map(String::as_str) {
        Some("active") => Ok(ACTIVE_TRACK),
        Some(t) => match t.parse::<u8>() {
            Ok(n @ 1..=16) => Ok(n - 1),
            _ => Err(format!("track {t:?}: 1..16 or active")),
        },
        None => Err("a track is missing (1..16 or active)".into()),
    }
}

fn num<T: std::str::FromStr>(s: Option<&String>, what: &str) -> Result<T, String> {
    s.and_then(|v| v.parse().ok()).ok_or(format!("{what} is missing or not a number"))
}

/// One exchange: the answer's status and data, or why there is none.
fn ask(l: &mut WishesLink, req: &LiveRequest) -> Result<(Status, Vec<u8>), String> {
    let r = l.exchange_live(req).map_err(|e| e.to_string())?.ok_or("no answer within the timeout (a build without 90 answers 2; stock does not answer)")?;
    Ok((Status::from_byte(r.status), r.data))
}

/// READ, retried while the DN2 makes the snapshot (status 5), at most 10 times 50 ms apart.
fn read(l: &mut WishesLink, seq: &mut Seq, track: u8) -> Result<WeditState, String> {
    for _ in 0..10 {
        let (st, data) = ask(l, &LiveRequest::wedit_read(seq.next(), track).map_err(|e| e.to_string())?)?;
        match st {
            Status::Ok => return WeditState::decode(&data).ok_or(format!("READ answer of {} bytes does not decode: {data:02x?}", data.len())),
            Status::AskAgain => sleep(Duration::from_millis(50)),
            other => return Err(format!("READ refused: {}", other.text())),
        }
    }
    Err("READ: still status 5 after 10 tries".into())
}

fn read_cmd(args: &[String]) -> Result<(), String> {
    let track = parse_track(args.get(2))?;
    let mut l = open(args)?;
    let s = read(&mut l, &mut Seq::new(), track)?;
    println!("{s:#?}");
    Ok(())
}

fn pace_cmd(args: &[String]) -> Result<(), String> {
    let t = parse_track(args.get(2))?;
    let n: usize = args.get(3).and_then(|v| v.parse().ok()).unwrap_or(1000);
    let mut l = open(args)?;
    let mut seq = Seq::new();
    let (mut ms, mut none, mut again) = (Vec::with_capacity(n), 0, 0);
    for _ in 0..n {
        let at = std::time::Instant::now();
        let r = l.exchange_live(&LiveRequest::wedit_read(seq.next(), t).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
        match r.map(|r| Status::from_byte(r.status)) {
            None => none += 1,
            Some(Status::AskAgain) => again += 1,
            Some(_) => ms.push(at.elapsed().as_secs_f64() * 1000.0),
        }
        sleep(Duration::from_millis(5));
    }
    ms.sort_by(f64::total_cmp);
    let at = |q: f64| ms.get(((ms.len() as f64 - 1.0) * q) as usize).copied().unwrap_or(f64::NAN);
    println!("{n} READs: {none} without an answer, {again} \"ask again\"; ms: half under {:.1}, 99 % under {:.1}, longest {:.1}", at(0.5), at(0.99), at(1.0));
    Ok(())
}

fn hand_cmd(args: &[String]) -> Result<(), String> {
    use wishmidi::wedit::F2Item;
    let t = parse_track(args.get(2))?;
    let midi = crate::midi::Midi::start(egui::Context::default());
    let c = midi.wedit.clone();
    c.start(&midi);
    let value = |item: WeditItem| -> Result<u16, String> {
        c.read(&midi, t);
        sleep(Duration::from_millis(400));
        c.track(t).and_then(|s| crate::wedit_ui::state_value(&s, item)).ok_or_else(|| format!("{} was not read: {:?}", item.name(), c.view().last_problem))
    };
    let mut bad = 0;
    for item in [WeditItem::Filter2(F2Item::Freq), WeditItem::Filter2(F2Item::Res)] {
        let before = value(item)?;
        c.set_dragging(true);
        let mut sent = before;
        for k in 0..120u16 {
            sent = if k < 60 { 10 + k } else { 130 - k };
            c.set(&midi, t, item, sent).map_err(|e| e.to_string())?;
            if k % 12 == 5 {
                c.read(&midi, t);
            }
            sleep(Duration::from_millis(16));
            if let Some(p) = c.view().last_problem {
                println!("  at change {k}: {p:?}");
                bad += 1;
                break;
            }
        }
        c.set_dragging(false);
        c.end_drag(&midi);
        sleep(Duration::from_millis(600));
        let now = value(item)?;
        c.set(&midi, t, item, before).map_err(|e| e.to_string())?;
        c.end_drag(&midi);
        sleep(Duration::from_millis(600));
        let after = value(item)?;
        let ok = now == sent && after == before;
        bad += u32::from(!ok);
        println!("{} {}: was {before}, dragged to {sent}, the DN2 has {now}, put back: {after}", if ok { "PASS" } else { "FAIL" }, item.name());
    }
    c.stop(&midi);
    sleep(Duration::from_millis(300));
    if bad == 0 { Ok(()) } else { Err(format!("{bad} problems")) }
}

fn set_cmd(args: &[String]) -> Result<(), String> {
    let track = parse_track(args.get(2))?;
    let (area, item): (u8, u8) = (num(args.get(3), "AREA")?, num(args.get(4), "ITEM")?);
    let value: u16 = num(args.get(5), "VALUE")?;
    let gen: u8 = args.get(6).filter(|a| !a.starts_with("--")).map(|g| num(Some(g), "GEN")).transpose()?.unwrap_or(NO_GEN_CHECK);
    let it = WeditItem::from_codes(area, item).ok_or(format!("area {area} item {item}: not an item of command 90"))?;
    it.check(value).map_err(|e| e.to_string())?;
    let mut l = open(args)?;
    let mut seq = Seq::new();
    println!("SET T{} {} = {value} (area {area}, item {item}, base gen {gen})", if track == ACTIVE_TRACK { "active".to_string() } else { (track + 1).to_string() }, it.name());
    let (st, data) = ask(&mut l, &LiveRequest::wedit_set(seq.next(), track, it, value, gen).map_err(|e| e.to_string())?)?;
    if st != Status::Ok {
        return Err(format!("SET refused: {}", st.text()));
    }
    let ack = SetAck::decode(&data).ok_or(format!("SET answer does not decode: {data:02x?}"))?;
    println!("queued: ticket {}, {} in the queue", ack.ticket, ack.queued);
    // the SET is applied in the DN2's next UI pass: read back until its ticket has a result
    let back = if track == ACTIVE_TRACK || area == 5 { ACTIVE_TRACK } else { track };
    for _ in 0..20 {
        sleep(Duration::from_millis(60));
        let s = read(&mut l, &mut seq, back)?;
        if let Some(r) = s.result_of(ack.ticket) {
            println!("ticket {}: {} ({})", ack.ticket, r.text(), r.code());
            println!("track gen {}, kit gen {}", s.track_gen, s.kit_gen);
            println!("{s:#?}");
            return if r.is_fine() || r == Reason::Done { Ok(()) } else { Err(format!("not applied: {}", r.text())) };
        }
    }
    Err(format!("ticket {} has no result after ~1.2 s", ack.ticket))
}

/// `--wedit drag T AREA ITEM V1,V2,..`: a knob drag as the DN2 sees it. NOTICES on (60 s), one READ for the base
/// generation, the SETs back to back (each waits only for its queued answer), READs until every ticket has a result,
/// the 91 pushes counted, NOTICES off.
fn drag_cmd(args: &[String]) -> Result<(), String> {
    let track = parse_track(args.get(2))?;
    let (area, item): (u8, u8) = (num(args.get(3), "AREA")?, num(args.get(4), "ITEM")?);
    let values: Vec<u16> = args.get(5).ok_or("VALUES (comma-separated) is missing")?.split(',').map(|v| v.trim().parse().map_err(|_| format!("value {v:?}"))).collect::<Result<_, _>>()?;
    let it = WeditItem::from_codes(area, item).ok_or(format!("area {area} item {item}: not an item of command 90"))?;
    for v in &values {
        it.check(*v).map_err(|e| e.to_string())?;
    }
    let mut l = open(args)?;
    let mut seq = Seq::new();
    let (st, data) = ask(&mut l, &LiveRequest::wedit_notices(seq.next(), 60).map_err(|e| e.to_string())?)?;
    println!("NOTICES 60: {} {:?}", st.text(), NoticesAck::decode(&data));
    let first = read(&mut l, &mut seq, track)?;
    let gen = if area == 5 { first.kit_gen } else { first.track_gen };
    println!("READ: track gen {}, kit gen {}; base gen {gen}", first.track_gen, first.kit_gen);
    let started = std::time::Instant::now();
    let mut tickets = Vec::new();
    for v in &values {
        let (st, data) = ask(&mut l, &LiveRequest::wedit_set(seq.next(), track, it, *v, gen).map_err(|e| e.to_string())?)?;
        let ack = SetAck::decode(&data);
        println!("SET {} = {v}: {} {:?} at {} ms", it.name(), st.text(), ack, started.elapsed().as_millis());
        if let Some(a) = ack {
            tickets.push((a.ticket, *v));
        }
    }
    let mut pushes = Vec::new();
    let mut last = None;
    for _ in 0..30 {
        pushes.extend(l.poll_pushes(Duration::from_millis(60)).map_err(|e| e.to_string())?);
        let s = read(&mut l, &mut seq, track)?;
        let done = tickets.iter().all(|(t, _)| s.result_of(*t).is_some());
        last = Some(s);
        if done {
            break;
        }
    }
    sleep(Duration::from_millis(300));
    pushes.extend(l.poll_pushes(Duration::from_millis(50)).map_err(|e| e.to_string())?);
    let s = last.ok_or("no READ after the SETs")?;
    for (t, v) in &tickets {
        println!("ticket {t} ({v}): {}", s.result_of(*t).map(|r| format!("{} ({})", r.text(), r.code())).unwrap_or("no result".into()));
    }
    println!("final READ: track gen {}, kit gen {}, amounts {:?}, swap {:?}", s.track_gen, s.kit_gen, s.amount, s.swap);
    println!("91 pushes: {}", pushes.len());
    for r in &pushes {
        match wishmidi::Push::from_reply(r) {
            Some(p) => println!("  push seq {}: tracks {:?} (1-based), kit changed {}, kit gen {}, T1 gen {}", p.seq, p.tracks().iter().map(|t| t + 1).collect::<Vec<_>>(), p.kit_changed, p.kit_gen, p.track_gen[0]),
            None => println!("  push not decoded: {:02x?}", r.data),
        }
    }
    let (st, data) = ask(&mut l, &LiveRequest::wedit_notices(seq.next(), 0).map_err(|e| e.to_string())?)?;
    println!("NOTICES 0: {} {:?}", st.text(), NoticesAck::decode(&data));
    Ok(())
}

/// One SET and the READ that shows its value; an error when the DN2 refuses it or shows another value.
fn put(l: &mut WishesLink, seq: &mut Seq, track: u8, it: WeditItem, value: u16) -> Result<(), String> {
    let on = if it.area() == Area::KitFx { ACTIVE_TRACK } else { track };
    let say = |e: String| format!("{} = {value}: {e}", it.name());
    it.check(value).map_err(|e| e.to_string())?;
    let ticket = loop {
        let (st, data) = ask(l, &LiveRequest::wedit_set(seq.next(), on, it, value, NO_GEN_CHECK).map_err(|e| e.to_string())?)?;
        match st {
            Status::Ok => break SetAck::decode(&data).ok_or_else(|| say("the answer does not decode".into()))?.ticket,
            Status::AskAgain => sleep(Duration::from_millis(50)),
            other => return Err(say(other.text().to_string())),
        }
    };
    for _ in 0..30 {
        sleep(Duration::from_millis(30));
        let s = read(l, seq, track)?;
        if let Some(r) = s.result_of(ticket) {
            let now = crate::wedit_ui::state_value(&s, it);
            return match r {
                Reason::Done if now == Some(value) => Ok(()),
                Reason::Done => {
                    // late, or lost?
                    let came = (1..=20).find(|_| {
                        sleep(Duration::from_millis(30));
                        read(l, seq, track).is_ok_and(|s| crate::wedit_ui::state_value(&s, it) == Some(value))
                    });
                    Err(say(format!("done, but the DN2 showed {now:?}; the value came {}", came.map_or("never".into(), |n| format!("{n} READs later")))))
                }
                other => Err(say(other.text().to_string())),
            };
        }
    }
    Err(say("no result".into()))
}

/// The INSERT's and the swaps' items of `st`, in the order that puts them back (a TYPE before its MIX and knobs).
fn kept(st: &WeditState) -> Vec<(WeditItem, u16)> {
    let swaps = [FxSlot::A, FxSlot::B, FxSlot::C].into_iter().flat_map(|s| [WeditItem::FxSwap(s), WeditItem::FxAmount(s)]);
    let kit = [KitItem::Chorus, KitItem::Delay, KitItem::Reverb].into_iter().map(WeditItem::Kit);
    let ty = WeditItem::Insert(InsertField::Type);
    let items = swaps.chain(kit).chain([ty]).chain(insert_items(st.insert.ty));
    items.filter_map(|i| Some((i, crate::wedit_ui::state_value(st, i)?))).collect()
}

/// MIX and the places of an INSERT type.
fn insert_items(ty: u8) -> Vec<WeditItem> {
    let places = crate::inserts::effect(ty).map(|e| e.places.as_slice()).unwrap_or_default();
    let mix = (!places.is_empty()).then_some(InsertField::Mix);
    mix.into_iter().chain(places.iter().map(|p| p.field)).map(WeditItem::Insert).collect()
}

fn effects_cmd(args: &[String]) -> Result<(), String> {
    let track = parse_track(args.get(2))?;
    let mut l = open(args)?;
    let mut seq = Seq::new();
    let before = read(&mut l, &mut seq, track)?;
    let (mut good, mut bad) = (0, Vec::new());
    let mut go = |l: &mut WishesLink, seq: &mut Seq, it: WeditItem, v: u16| match put(l, seq, track, it, v) {
        Ok(()) => good += 1,
        Err(e) => {
            println!("  FAIL {e}");
            bad.push(e);
        }
    };
    for e in crate::inserts::effects() {
        go(&mut l, &mut seq, WeditItem::Insert(InsertField::Type), e.ty.into());
        // the values this type had, put back before the next one
        let own = read(&mut l, &mut seq, track)?;
        let values: Vec<(WeditItem, u16)> = insert_items(e.ty).into_iter().filter_map(|i| Some((i, crate::wedit_ui::state_value(&own, i)?))).collect();
        for (it, was) in &values {
            let switch = e.places.iter().any(|p| p.switch && WeditItem::Insert(p.field) == *it);
            let tries: &[u16] = if switch { &[127, 0] } else if *it == WeditItem::Insert(InsertField::PGain) { &[32, 95] } else { &[0, 127, 77] };
            tries.iter().chain([was]).for_each(|v| go(&mut l, &mut seq, *it, *v));
        }
        println!("INSERT {}: {} knobs", e.name, values.len());
    }
    for slot in [FxSlot::A, FxSlot::B, FxSlot::C] {
        for (v, _) in crate::wedit_ui::swap_options("stock") {
            go(&mut l, &mut seq, WeditItem::FxSwap(slot), v);
            go(&mut l, &mut seq, WeditItem::FxAmount(slot), 40 + v);
        }
        println!("FX swap {}", slot.name());
    }
    for kit in [KitItem::Chorus, KitItem::Delay, KitItem::Reverb] {
        (0..=kit.max()).for_each(|v| go(&mut l, &mut seq, WeditItem::Kit(kit), v));
        println!("{}", kit.name());
    }
    kept(&before).into_iter().for_each(|(it, v)| go(&mut l, &mut seq, it, v));
    let after = read(&mut l, &mut seq, track)?;
    // what the DN2 shows: OFF has no MIX of its own (a TYPE pick leaves it at 0)
    let same = kept(&before) == kept(&after);
    for (a, b) in kept(&before).iter().zip(&kept(&after)).filter(|(a, b)| a != b) {
        println!("  {} was {}, {} is {}", a.0.name(), a.1, b.0.name(), b.1);
    }
    println!("{good} edits shown by the DN2 as set, {} not; as before: {same}", bad.len());
    if bad.is_empty() && same { Ok(()) } else { Err("not every edit went through".into()) }
}

fn notices_cmd(args: &[String]) -> Result<(), String> {
    let lease: u16 = num(args.get(2), "SECONDS")?;
    let mut l = open(args)?;
    let (st, data) = ask(&mut l, &LiveRequest::wedit_notices(Seq::new().next(), lease).map_err(|e| e.to_string())?)?;
    if st != Status::Ok {
        return Err(format!("NOTICES refused: {}", st.text()));
    }
    let a = NoticesAck::decode(&data).ok_or(format!("NOTICES answer does not decode: {data:02x?}"))?;
    println!("NOTICES {}: lease left {} s", if a.on { "on" } else { "off" }, a.lease_left_s);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tracks_are_one_based_or_active() {
        assert_eq!(parse_track(Some(&"1".to_string())), Ok(0));
        assert_eq!(parse_track(Some(&"16".to_string())), Ok(15));
        assert_eq!(parse_track(Some(&"active".to_string())), Ok(ACTIVE_TRACK));
        assert!(parse_track(Some(&"17".to_string())).is_err());
        assert!(parse_track(None).is_err());
    }
}
