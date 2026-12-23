// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Parameter names and ranges per machine type, read from design/params.json (embedded at build time).
//!
//! Every dn2-wishes machine (types 5, 6, 8..13, 17..20, 51..57) reuses WaveTone's ids 0x00fe..0x0116, so the names
//! depend on the track's machine type and, for DRUM (56), Monomachine (6) and PERC (5), on the selector parameter:
//! the choice is `(value * choices) >> 7` with the selector's 0..127 value (params.json `dn2_wishes_rule`; the
//! scale of the stored selector value is inferred, not measured).

use serde_json::Value;
use std::collections::HashMap;
use std::sync::OnceLock;

static PARAMS_JSON: &str = include_str!("../../../design/params.json");
/// RIFT's machines (tools/sync_rift.py copies them from dn2-wishes), in the same form.
static RIFT_JSON: &str = include_str!("../../../design/rift.json");
/// The lamps' own tables, one per lamp, as the firmware side writes them (`python -m dnfw.lampise.table`,
/// `src/dnfw/lampise/lamps/*.json`; copied verbatim from Wishes 2.0's claude/tabroom b5b34d77 until those files are on main):
/// `{lamp, final, machines: [{owner, machine, name, short, pages: [[{label, name, default, min, max, record, values}]]}]}`.
static LAMP_TABLES: [&str; 2] = [include_str!("../../../design/lamps/digikit.json"), include_str!("../../../design/lamps/terrain.json")];

/// The stock machines whose records a wide machine's 40 frame slots borrow (FM Tone, WaveTone, FM Drum, Swarmer: Wishes'
/// `dnfw.engines.machines WIDE_RECORD_MAP`, docs/design/dsp-load/wide-40.md): each record sits on the same slot as in its own
/// machine, so its Overbridge id and slot are that machine's.
const WIDE_RECORD_MACHINES: [u8; 4] = [1, 0, 2, 3];

/// A wide machine the DN2 holds this power-on (LAMPS STATUS op 4): its runtime type (64..95), owner, number, name.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct WideMachine {
    pub ty: u8,
    pub owner: u16,
    pub machine: u16,
    pub name: String,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Param {
    pub id: u16,
    pub short: String,
    pub name: String,
    pub min: f32,
    pub max: f32,
    pub default: f32,
    /// Firmware sound-value slot (25..64 for the machine window), -1 if none.
    pub slot: i32,
    /// Stock OS 1.12 parameter record (0..320) whose display rule the DN2 uses, -1 if none.
    pub record: i32,
    /// Knob place such as "1A" (dn2-wishes machines only).
    pub knob: Option<String>,
    /// The page the table puts it on (SYN, Filter, Amp, LFO1.., FX, Src, CC ...), if any.
    pub page: Option<String>,
    /// A choice's names (RIFT's machines; the others' are in the app's display rules).
    pub choices: Vec<String>,
    pub style: Style,
}

/// How a RIFT knob without choices reads.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum Style {
    #[default]
    Plain,
    /// -64..+63 around its middle.
    Middle,
    /// An input gain in dB.
    Gain,
    /// A knob that does nothing yet: "--".
    Unused,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Selector {
    pub id: u16,
    pub short: String,
    pub choices: Vec<String>,
}

#[derive(Debug, Clone, PartialEq)]
pub struct MachineInfo {
    pub type_id: u8,
    pub name: String,
    pub whose: String,
    pub selector: Option<Selector>,
    /// The default list (`params`; for selector machines the first choice).
    pub params: Vec<Param>,
    /// Per choice, in the selector's order (empty for machines without a selector).
    pub variants: Vec<(String, Vec<Param>)>,
    /// The titles of its pages on the DN2 (RIFT's machines), in the order of the knobs' places.
    pub pages: Vec<String>,
    /// A lamp machine's module (its lamp table's `module`, e.g. "em/terreno"): what names its icon (`design/lamps/icons.json`).
    pub module: Option<String>,
}

#[derive(Debug)]
pub struct Catalog {
    machines: HashMap<u8, MachineInfo>,
    /// The non-machine parameters ("common": filter, amp, LFOs, FX, MIDI track ...) by id; the first entry of an id wins.
    common: HashMap<u16, Param>,
}

/// What the UI shows for one track.
pub struct TrackParams<'a> {
    pub machine: Option<&'a MachineInfo>,
    /// The selected variant's name (KICK, SID 6581, TRX-BD ...), if the machine has a selector.
    pub variant: Option<&'a str>,
    pub params: &'a [Param],
}

/// TRX-SD as a machine of its own (wishes' lampdesc.py TRXSD): MACHINEDRUM's first eight knobs and their scales, with its
/// own names; the defaults are what the DN2 stores when MACHINE SEL picks it (read 2026-12-19).
fn trx_sd(base: &Catalog) -> Option<(u8, MachineInfo)> {
    const KNOBS: [(&str, &str, f32); 8] = [
        ("PTCH", "Pitch", 64.0),
        ("DEC", "Decay", 34.0),
        ("BUMP", "Pitch Bump", 0.0),
        ("BENV", "Bump Envelope", 64.0),
        ("SNAP", "Snap", 64.0),
        ("TONE", "Tone", 64.0),
        ("TUNE", "Tune", 64.0),
        ("CLIP", "Clip", 0.0),
    ];
    let from = base.machines.get(&5)?.params.iter();
    let params = from.zip(KNOBS).map(|(p, (short, name, default))| Param { short: short.into(), name: name.into(), default, ..p.clone() }).collect();
    let t = crate::machines::TRX_SD;
    Some((t, MachineInfo { type_id: t, name: "TRX-SD".into(), whose: "dn2-wishes, MD lamp".into(), selector: None, params, variants: Vec::new(), pages: Vec::new(), module: None }))
}

impl Catalog {
    pub fn embedded() -> &'static Catalog {
        static C: OnceLock<Catalog> = OnceLock::new();
        C.get_or_init(|| {
            let base = Catalog::parse(PARAMS_JSON).expect("design/params.json is valid");
            let rift = Catalog::parse(RIFT_JSON).expect("design/rift.json is valid");
            let trx = trx_sd(&base);
            Catalog { machines: base.machines.into_iter().chain(rift.machines).chain(trx).collect(), common: base.common }
        })
    }

    /// The embedded catalog with this power-on's wide machines under their runtime types: a machine `design/lamps/*.json`
    /// knows (by owner + number, else by name) brings its pages, any other only its name. One catalog per set of wide
    /// machines, kept for the run (the set changes only when the DN2 restarts with other lamps).
    pub fn with_wide(wide: &[WideMachine]) -> &'static Catalog {
        static CACHE: OnceLock<std::sync::Mutex<HashMap<Vec<WideMachine>, &'static Catalog>>> = OnceLock::new();
        if wide.is_empty() {
            return Catalog::embedded();
        }
        let cache = CACHE.get_or_init(Default::default);
        let mut c = cache.lock().unwrap_or_else(|e| e.into_inner());
        c.entry(wide.to_vec()).or_insert_with(|| Box::leak(Box::new(Catalog::embedded().plus_wide(wide))))
    }

    fn plus_wide(&self, wide: &[WideMachine]) -> Catalog {
        let defs: Vec<Value> = LAMP_TABLES.iter().filter_map(|t| serde_json::from_str::<Value>(t).ok()).flat_map(|v| v.get("machines").and_then(Value::as_array).cloned().unwrap_or_default()).collect();
        let mut machines = self.machines.clone();
        for w in wide {
            let by_id = defs.iter().find(|d| d["owner"].as_u64() == Some(w.owner as u64) && d["machine"].as_u64() == Some(w.machine as u64));
            let by_name = || defs.iter().find(|d| d["name"].as_str().is_some_and(|n| n.eq_ignore_ascii_case(&w.name)));
            let info = by_id.or_else(by_name).map(|d| self.lamp_machine(w.ty, d)).unwrap_or_else(|| MachineInfo {
                type_id: w.ty,
                name: w.name.clone(),
                whose: format!("lamp owner {:#06x}", w.owner),
                selector: None,
                params: Vec::new(),
                variants: Vec::new(),
                pages: Vec::new(),
                module: None,
            });
            machines.insert(w.ty, info);
        }
        Catalog { machines, common: self.common.clone() }
    }

    /// One machine of a lamp table: each knob's sound record becomes the Overbridge parameter a stock machine has on that
    /// record (WaveTone's first, then FM Tone's, FM Drum's, Swarmer's: the records a wide machine's slots borrow; the app's
    /// ids are the record's); a knob on a record none of them has is left out. Knob places 1A.., one row per page.
    fn lamp_machine(&self, ty: u8, d: &Value) -> MachineInfo {
        let stock: Vec<&Param> = WIDE_RECORD_MACHINES.iter().filter_map(|t| self.machine(*t)).flat_map(|m| &m.params).collect();
        let pages = d["pages"].as_array().cloned().unwrap_or_default();
        let mut params = Vec::new();
        for (p, page) in pages.iter().enumerate() {
            for (k, knob) in page.as_array().into_iter().flatten().enumerate() {
                let Some(base) = knob["record"].as_i64().and_then(|r| stock.iter().find(|w| w.record as i64 == r)) else { continue };
                let num = |key: &str, or: f32| knob[key].as_f64().map_or(or, |v| v as f32);
                params.push(Param {
                    short: knob["label"].as_str().unwrap_or(&base.short).to_string(),
                    name: knob["name"].as_str().unwrap_or(&base.name).to_string(),
                    min: num("min", 0.0),
                    max: num("max", 127.0),
                    default: num("default", 0.0),
                    knob: Some(format!("{}{}", p + 1, (b'A' + k as u8) as char)),
                    page: Some("SYN".into()),
                    choices: names(&knob["values"]),
                    ..(*base).clone()
                });
            }
        }
        let name = d["name"].as_str().unwrap_or("?").to_string();
        let titles = (0..pages.len()).map(|p| if pages.len() == 1 { name.clone() } else { format!("{name} {}", p + 1) }).collect();
        let module = d["module"].as_str().map(str::to_string);
        MachineInfo { type_id: ty, name, whose: format!("lamp {}", module.as_deref().unwrap_or("")), selector: None, params, variants: Vec::new(), pages: titles, module }
    }

    pub fn parse(json: &str) -> Result<Catalog, String> {
        let root: Value = serde_json::from_str(json).map_err(|e| e.to_string())?;
        let machines = root.get("machines").and_then(Value::as_object).ok_or("no machines")?;
        let mut out = HashMap::new();
        for (k, m) in machines {
            let type_id: u8 = k.parse().map_err(|_| format!("machine key {k}"))?;
            out.insert(type_id, parse_machine(type_id, m)?);
        }
        let mut common = HashMap::new();
        for p in root.get("common").and_then(Value::as_array).into_iter().flatten() {
            let p = parse_param(p)?;
            common.entry(p.id).or_insert(p);
        }
        Ok(Catalog { machines: out, common })
    }

    /// A non-machine parameter (filter, amp, LFO, FX, MIDI track ...) by its Overbridge id.
    pub fn common(&self, id: u16) -> Option<&Param> {
        self.common.get(&id)
    }

    pub fn machine(&self, type_id: u8) -> Option<&MachineInfo> {
        self.machines.get(&type_id)
    }

    /// Every machine in the table, by type id.
    pub fn machines(&self) -> Vec<&MachineInfo> {
        let mut v: Vec<&MachineInfo> = self.machines.values().collect();
        v.sort_by_key(|m| m.type_id);
        v
    }

    pub fn machine_name(&self, type_id: u8) -> String {
        match self.machine(type_id) {
            Some(m) => m.name.clone(),
            None => format!("Type {type_id}"),
        }
    }

    /// The choice (0..) a selector's record value picks: its knob over the record's span (`(v - lo) x 254 + top) /
    /// (2 top)`, 0..127, as dn2-wishes' pages read it, md_page.c mnm_k), then `knob x n >> 7`. The same as the
    /// firmware's thresholds for DRUM's TYPE and MONOMACHINE's ENGN (0..100 records) and the plain value on a
    /// 0..127 record (PERC's TYPE). `None` for a machine without a selector.
    pub fn selector_choice(&self, type_id: u8, v: u8) -> Option<usize> {
        let m = self.machine(type_id)?;
        let sel = m.selector.as_ref()?;
        let n = sel.choices.len().max(1);
        let (lo, top) = m.params.iter().find(|p| p.id == sel.id).map(|p| (p.min as i32, (p.max - p.min) as i32)).unwrap_or((0, 127));
        let top = top.max(1);
        let k = (((v as i32 - lo).clamp(0, top) * 254 + top) / (2 * top)) as usize;
        Some((k * n >> 7).min(n - 1))
    }

    /// The parameter list for a track of `type_id`; `selector_value` is the selector's record value if known.
    pub fn track_params(&self, type_id: u8, selector_value: Option<u8>) -> TrackParams<'_> {
        let Some(m) = self.machine(type_id) else {
            return TrackParams { machine: None, variant: None, params: &[] };
        };
        if let Some(idx) = selector_value.and_then(|v| self.selector_choice(type_id, v)) {
            if let Some((name, list)) = m.variants.get(idx) {
                return TrackParams { machine: Some(m), variant: Some(name), params: list };
            }
        }
        let variant = m.variants.first().map(|(n, _)| n.as_str());
        TrackParams { machine: Some(m), variant, params: &m.params }
    }
}

fn parse_machine(type_id: u8, m: &Value) -> Result<MachineInfo, String> {
    let name = m["name"].as_str().unwrap_or("?").to_string();
    let whose = m["whose"].as_str().unwrap_or("").to_string();
    let params = m.get("params").map(parse_list).transpose()?.unwrap_or_default();
    let selector = m.get("selector").and_then(|s| {
        Some(Selector {
            id: parse_id(&s["id"])?,
            short: s["short"].as_str().unwrap_or("").to_string(),
            choices: s["choices"].as_array()?.iter().filter_map(|c| c.as_str().map(str::to_string)).collect(),
        })
    });
    let mut variants = Vec::new();
    if let Some(sel) = &selector {
        let table = ["params_by_type", "params_by_engine", "params_by_machine"].iter().find_map(|k| m.get(*k)).and_then(Value::as_object);
        if let Some(table) = table {
            for c in &sel.choices {
                // a choice a build leaves out keeps its place with the default list
                let list = table.get(c).map(parse_list).transpose()?.unwrap_or_else(|| params.clone());
                variants.push((c.clone(), list));
            }
        }
    }
    Ok(MachineInfo { type_id, name, whose, selector, params, variants, pages: names(&m["pages"]), module: None })
}

fn names(v: &Value) -> Vec<String> {
    v.as_array().into_iter().flatten().filter_map(|c| c.as_str().map(str::to_string)).collect()
}

fn parse_list(v: &Value) -> Result<Vec<Param>, String> {
    let a = v.as_array().ok_or("params is not a list")?;
    a.iter().map(parse_param).collect()
}

fn parse_id(v: &Value) -> Option<u16> {
    let s = v.as_str()?;
    u16::from_str_radix(s.trim_start_matches("0x"), 16).ok()
}

fn parse_param(p: &Value) -> Result<Param, String> {
    let id = parse_id(&p["id"]).or_else(|| p["id_dec"].as_u64().map(|x| x as u16)).ok_or("param without id")?;
    let f = |k: &str| p[k].as_f64().unwrap_or(0.0) as f32;
    Ok(Param {
        id,
        short: p["short"].as_str().unwrap_or("").to_string(),
        name: p["name"].as_str().unwrap_or("").to_string(),
        min: f("min"),
        max: f("max"),
        default: f("default"),
        slot: p["slot"].as_i64().unwrap_or(-1) as i32,
        record: p["record"].as_i64().unwrap_or(-1) as i32,
        knob: p["knob"].as_str().map(str::to_string),
        page: p["page"].as_str().map(str::to_string),
        choices: names(&p["choices"]),
        style: match (&p["unused"], &p["gain"], &p["middle"]) {
            (Value::Bool(true), ..) => Style::Unused,
            (_, Value::Bool(true), _) => Style::Gain,
            (.., Value::Bool(true)) => Style::Middle,
            _ => Style::Plain,
        },
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn wide_machines_take_their_pages_by_owner_and_number_or_by_name() {
        let wide = [
            WideMachine { ty: 64, owner: 0x3F7F, machine: 400, name: "PD".into() },
            WideMachine { ty: 65, owner: 0x2105, machine: 7, name: "PLUCK".into() },
            WideMachine { ty: 66, owner: 0x2106, machine: 0, name: "NEWONE".into() },
        ];
        let c = Catalog::with_wide(&wide);
        assert_eq!(c.machine_name(64), "PD");
        let pd = c.machine(64).unwrap();
        assert_eq!(pd.params.iter().map(|p| (p.short.as_str(), p.id, p.default as u8)).collect::<Vec<_>>(), [("PD", 0x0101, 0), ("CURV", 0x010f, 0), ("DET", 0x0110, 40), ("FOLD", 0x0111, 0)]);
        assert_eq!(c.machine(65).unwrap().params[2].short, "BRIG", "PLUCK found by its name under another owner");
        assert_eq!(c.machine_name(66), "NEWONE");
        assert!(c.machine(66).unwrap().params.is_empty());
        assert!(std::ptr::eq(c, Catalog::with_wide(&wide)), "one catalog per set");
        assert!(std::ptr::eq(Catalog::with_wide(&[]), Catalog::embedded()));
    }

    #[test]
    fn terrain_has_all_forty_knobs_on_their_own_slots() {
        // what the DN2 reported on 2026-12-21 (LAMPS STATUS op 4): TERRN, test owner 0x3F7F, machine 404, type 68
        let c = Catalog::with_wide(&[WideMachine { ty: 68, owner: 0x3F7F, machine: 404, name: "TERRN".into() }]);
        let m = c.machine(68).unwrap();
        assert_eq!((m.name.as_str(), m.params.len(), m.pages.len()), ("TERRN", 40, 5));
        let mut slots: Vec<i32> = m.params.iter().map(|p| p.slot).collect();
        slots.sort();
        assert_eq!(slots, (25..=64).collect::<Vec<_>>(), "one knob a frame slot, 25..64 (wide-40.md)");
        let at = |k: &str| m.params.iter().find(|p| p.knob.as_deref() == Some(k)).unwrap();
        // BANK: FM Drum's record 264 on slot 26; ZOOM: FM Tone's 206 on slot 31; POSX: Swarmer's 295 on slot 29
        assert_eq!((at("1B").short.as_str(), at("1B").record, at("1B").slot, at("1B").id), ("BANK", 264, 26, 0x013d));
        assert_eq!(at("1B").choices.len(), 8);
        assert_eq!((at("1G").short.as_str(), at("1G").slot), ("ZOOM", 31));
        assert_eq!((at("1E").short.as_str(), at("1E").slot), ("POSX", 29));
        assert_eq!((at("5H").short.as_str(), at("5H").record), ("DTKY", 233));
        assert_eq!(m.pages[4], "TERRN 5");
        assert_eq!(m.module.as_deref(), Some("em/terreno"));
    }

    #[test]
    fn no_machine_lists_a_knob_twice() {
        // every machine of the app, the lamp machines the DN2 reported on 2026-12-21 included: one id and one slot per knob
        let wide: Vec<WideMachine> = [(400, "PD"), (401, "ANALOG"), (402, "BD"), (403, "PLUCK"), (404, "TERRN")]
            .iter()
            .enumerate()
            .map(|(k, (m, n))| WideMachine { ty: 64 + k as u8, owner: 0x3F7F, machine: *m, name: n.to_string() })
            .collect();
        for m in Catalog::with_wide(&wide).machines() {
            for (variant, list) in m.variants.iter().map(|(n, l)| (n.as_str(), l)).chain([("", &m.params)]) {
                let mut ids: Vec<u16> = list.iter().map(|p| p.id).collect();
                ids.sort();
                let n = ids.len();
                ids.dedup();
                assert_eq!(ids.len(), n, "{} {variant}: an id twice", m.name);
            }
        }
    }

    #[test]
    fn embedded_catalog_has_every_machine() {
        let c = Catalog::embedded();
        for t in [0u8, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 17, 18, 19, 20, 51, 52, 53, 54, 55, 56, 57] {
            assert!(c.machine(t).is_some(), "type {t}");
        }
        assert_eq!(c.machine_name(56), "Drum");
        assert_eq!(c.machine_name(2), "FM Drum");
        assert_eq!(c.machine_name(7), "Type 7");
    }

    #[test]
    fn trx_sd_has_machinedrums_first_eight_places() {
        let m = Catalog::embedded().machine(58).unwrap();
        let slots: Vec<i32> = m.params.iter().map(|p| p.slot).collect();
        assert_eq!(slots, [25, 31, 41, 30, 43, 44, 47, 38]);
        assert_eq!((m.params[1].short.as_str(), m.params[1].min, m.params[7].short.as_str()), ("DEC", 4.0, "CLIP"));
    }

    #[test]
    fn rifts_machines_are_the_ones_the_list_names() {
        let c = Catalog::embedded();
        for (t, name) in crate::machines::RIFT {
            let m = c.machine(t).unwrap_or_else(|| panic!("{name}"));
            assert_eq!(m.name.to_uppercase(), name);
            for (_, list) in m.variants.iter().chain([&(String::new(), m.params.clone())]) {
                let mut slots: Vec<i32> = list.iter().map(|p| p.slot).collect();
                slots.sort();
                slots.dedup();
                assert_eq!(slots.len(), list.len(), "{name}: one slot, one knob");
                assert!(list.iter().all(|p| p.default <= p.max && p.max <= 127.0 && p.slot >= 25), "{name}");
            }
        }
        // JUNCTION's TYPE and LIGATURE's PATCH name other knobs
        let label = |t: u8, v: u8, at: usize| c.track_params(t, Some(v)).params[at].short.clone();
        assert_eq!((label(40, 0, 4), label(40, 120, 4)), ("THMP".into(), "PAD".into()));
        assert_eq!(label(39, 0, 8), "1SHAP");
    }

    #[test]
    fn drum_follows_the_selector() {
        let c = Catalog::embedded();
        let kick = c.track_params(56, Some(9));
        assert_eq!(kick.variant, Some("KICK"));
        assert_eq!(kick.params[0].short, "TUNE");
        assert_eq!(kick.params[0].id, 0x00fe);
        assert_eq!(kick.params[0].slot, 25);
        // TYPE's record holds 0..100: its knob (v x 254 + 100) / 200, then x 8 >> 7 (dn2-wishes' thresholds 13, 25,
        // 38, 50, 63, 76, 88)
        assert_eq!(c.track_params(56, Some(100)).variant, Some("TOM"));
        assert_eq!(c.track_params(56, Some(87)).variant, Some("RIDE"));
        assert_eq!(c.track_params(56, Some(88)).variant, Some("TOM"));
        assert_eq!(c.track_params(56, Some(12)).variant, Some("KICK"));
        assert_eq!(c.track_params(56, Some(13)).variant, Some("CLAP"));
        assert_eq!(c.track_params(56, Some(16)).variant, Some("CLAP"));
        let th = [13, 25, 38, 50, 63, 76, 88];
        for v in 0..=100u8 {
            assert_eq!(c.selector_choice(56, v), Some(th.iter().filter(|t| v >= **t).count()), "{v}");
            assert_eq!(c.selector_choice(6, v), Some([21, 41, 61, 81].iter().filter(|t| v >= **t).count()), "{v}");
        }
        assert_eq!(c.selector_choice(2, 0), None);
        // unknown selector: the default list
        assert_eq!(c.track_params(56, None).params[0].short, "TUNE");
    }

    #[test]
    fn perc_and_monomachine_selectors() {
        let c = Catalog::embedded();
        assert_eq!(c.track_params(6, Some(0)).variant, Some("SID 6581"));
        assert_eq!(c.track_params(6, Some(127)).variant, Some("VO-6"));
        assert_eq!(c.track_params(5, Some(0)).variant, Some("TRX-BD"));
        assert_eq!(c.track_params(5, Some(127)).variant, Some("PI-HH"));
    }

    #[test]
    fn common_parameters_by_id() {
        let c = Catalog::embedded();
        let f = c.common(0x27).unwrap();
        assert_eq!((f.short.as_str(), f.max, f.default), ("FREQ", 127.0, 127.0));
        assert_eq!(c.common(0x00ab).unwrap().name, "Channel");
        assert_eq!(c.common(0x00ae).unwrap().default, 32.0);
        assert!(c.common(0x7777).is_none());
    }

    #[test]
    fn stock_and_unknown_types() {
        let c = Catalog::embedded();
        assert_eq!(c.track_params(2, None).params.len(), 30);
        assert_eq!(c.track_params(4, None).params.len(), 0);
        assert!(c.track_params(7, None).machine.is_none());
    }
}
