// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
// The dn2-wishes Monomachine-style machines' controls, described from dn2-wishes' own tables (2026-12-17, its HEAD;
// ANALOG 2's filter records 256 257 240 253 removed by hand 2026-12-20, wishes claude/a2nofilt:
// dnfw.waverider.pages.mnm_c_header, dnfw.engines.units; FM+'s ratio names from the ROMs it reads). Checked: the
// 53,768 texts of every place, control and record value equal md_page.c's mu_value compiled natively on the same
// tables. Places in dn2-wishes' order (mnm_name_upper without the removed ones); a host's later choices at the end.
use super::wishes::{Ctl, Host, Kind, Place, Show};

pub const PLACES: [Place; 22] = [
    // 0: MONOMACHINE (ENGN choice 0)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Stock }, // PW
        Ctl { record: 242, lo: 4, top: 120, show: Show::Stock }, // PWAD
        Ctl { record: 254, lo: 0, top: 127, show: Show::Names { n: 2, idx: None, names: &["OFF", "ON"], retired: None } }, // PWRS
        Ctl { record: 241, lo: 0, top: 127, show: Show::Names { n: 5, idx: None, names: &["TRI", "SAW", "PULS", "MIX", "NOIS"], retired: None } }, // WAVE
        Ctl { record: 256, lo: 0, top: 127, show: Show::Names { n: 4, idx: None, names: &["OFF", "RING", "SYNC", "R+S"], retired: None } }, // MOD
        Ctl { record: 257, lo: 0, top: 127, show: Show::Names { n: 2, idx: None, names: &["MFRQ", "PRCH"], retired: None } }, // MSRC
        Ctl { record: 260, lo: 0, top: 127, show: Show::Stock }, // MFRQ
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 5, idx: None, names: &["SID", "WAVE", "DDRW", "DENS", "VO-6"], retired: None } }, // ENGN
        Ctl { record: 252, lo: 0, top: 127, show: Show::Stock }, // TUNE
    ] },
    // 1: FM+ STAT
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Names { n: 254, idx: Some(&FLIST), names: &["1/64", "1/32", "1/16", "3/32", "1/8", "5/32", "3/16", "1/4", "5/16", "3/8", "7/16", "1/2", "5/8", "3/4", "7/8", "1", "5/4", "3/2", "7/4", "2", "5/2", "3", "7/2", "4"], retired: None } }, // 1FRQ
        Ctl { record: 242, lo: 4, top: 120, show: Show::Stock }, // 1FIN
        Ctl { record: 254, lo: 0, top: 127, show: Show::Stock }, // 1ENV
        Ctl { record: 241, lo: 0, top: 127, show: Show::Stock }, // 1FB
        Ctl { record: 256, lo: 0, top: 127, show: Show::Names { n: 254, idx: Some(&FLIST), names: &["1/64", "1/32", "1/16", "3/32", "1/8", "5/32", "3/16", "1/4", "5/16", "3/8", "7/16", "1/2", "5/8", "3/4", "7/8", "1", "5/4", "3/2", "7/4", "2", "5/2", "3", "7/2", "4"], retired: None } }, // 2FRQ
        Ctl { record: 257, lo: 0, top: 127, show: Show::Stock }, // 2VOL
        Ctl { record: 260, lo: 0, top: 127, show: Show::Stock }, // TONE
        Ctl { record: 240, lo: 0, top: 100, show: Show::Stock }, // TUNE
    ] },
    // 2: FM+ PAR
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Names { n: 254, idx: Some(&FLIST), names: &["1/64", "1/32", "1/16", "3/32", "1/8", "5/32", "3/16", "1/4", "5/16", "3/8", "7/16", "1/2", "5/8", "3/4", "7/8", "1", "5/4", "3/2", "7/4", "2", "5/2", "3", "7/2", "4"], retired: None } }, // 1FRQ
        Ctl { record: 242, lo: 4, top: 120, show: Show::Stock }, // 1ENV
        Ctl { record: 254, lo: 0, top: 127, show: Show::Names { n: 254, idx: Some(&FLIST), names: &["1/64", "1/32", "1/16", "3/32", "1/8", "5/32", "3/16", "1/4", "5/16", "3/8", "7/16", "1/2", "5/8", "3/4", "7/8", "1", "5/4", "3/2", "7/4", "2", "5/2", "3", "7/2", "4"], retired: None } }, // 2FRQ
        Ctl { record: 241, lo: 0, top: 127, show: Show::Stock }, // 2ENV
        Ctl { record: 256, lo: 0, top: 127, show: Show::Names { n: 254, idx: Some(&FLIST), names: &["1/64", "1/32", "1/16", "3/32", "1/8", "5/32", "3/16", "1/4", "5/16", "3/8", "7/16", "1/2", "5/8", "3/4", "7/8", "1", "5/4", "3/2", "7/4", "2", "5/2", "3", "7/2", "4"], retired: None } }, // 3FRQ
        Ctl { record: 257, lo: 0, top: 127, show: Show::Stock }, // 3ENV
        Ctl { record: 260, lo: 0, top: 127, show: Show::Stock }, // TONE
        Ctl { record: 240, lo: 0, top: 100, show: Show::Stock }, // TUNE
    ] },
    // 3: FM+ DYN
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Cont { sqr: false } }, // 1FRQ
        Ctl { record: 242, lo: 4, top: 120, show: Show::Stock }, // 1FEN
        Ctl { record: 254, lo: 0, top: 127, show: Show::Stock }, // 1VOL
        Ctl { record: 241, lo: 0, top: 127, show: Show::Stock }, // 1VEN
        Ctl { record: 256, lo: 0, top: 127, show: Show::Cont { sqr: true } }, // 2FRQ
        Ctl { record: 257, lo: 0, top: 127, show: Show::Stock }, // 2ENV
        Ctl { record: 260, lo: 0, top: 127, show: Show::Stock }, // 2FB
        Ctl { record: 240, lo: 0, top: 100, show: Show::Stock }, // TUNE
    ] },
    // 4: ANALOG 2
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Names { n: 5, idx: None, names: &["SAW", "SQR", "TRI", "SIN", "PWM"], retired: None } }, // WAVE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::C, off: false, curve: 0 } }, // DTN
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // MIX
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // NOIS
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // DRV
        Ctl { record: 239, lo: 0, top: 120, show: Show::Names { n: 7, idx: None, names: &["OFF", "1", "2", "3", "4", "5", "6"], retired: None } }, // SWRM
        Ctl { record: 246, lo: 0, top: 100, show: Show::Semis { n: 49 } }, // SEMI
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // SDTN
        Ctl { record: 244, lo: 0, top: 100, show: Show::Names { n: 2, idx: None, names: &["OFF", "ON"], retired: None } }, // SYNC
        Ctl { record: 243, lo: 0, top: 120, show: Show::Names { n: 6, idx: None, names: &["=1", "SAW", "SQR", "TRI", "SIN", "PWM"], retired: None } }, // WAV2
        Ctl { record: 258, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // DRFT
        Ctl { record: 252, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // WDTH
        Ctl { record: 245, lo: 0, top: 127, show: Show::Unit { kind: Kind::Glid, off: true, curve: 0 } }, // GLID
        Ctl { record: 259, lo: 0, top: 2, show: Show::Names { n: 3, idx: None, names: &["OFF", "RATE", "TIME"], retired: None } }, // GLTY
    ] },
    // 5: DRONE
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // SPRD
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // CPL
        Ctl { record: 254, lo: 0, top: 127, show: Show::Names { n: 3, idx: None, names: &["PAIR", "CHN", "RING"], retired: None } }, // TOPO
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // CHAR
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::C10, off: false, curve: 1 } }, // DRFT
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Hz, off: false, curve: 2 } }, // TONE
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Hz100, off: true, curve: 3 } }, // BEAT
        Ctl { record: 240, lo: 0, top: 100, show: Show::Unit { kind: Kind::C10, off: false, curve: 4 } }, // DTUN
        Ctl { record: 239, lo: 0, top: 120, show: Show::Unit { kind: Kind::Glid, off: true, curve: 1 } }, // GLID
        Ctl { record: 246, lo: 0, top: 100, show: Show::Names { n: 2, idx: None, names: &["RATE", "TIME"], retired: None } }, // GLTY
        Ctl { record: 250, lo: 0, top: 100, show: Show::Names { n: 7, idx: None, names: &["-3oc", "-2oc", "-1oc", "0oct", "+1oc", "+2oc", "+3oc"], retired: None } }, // OCT
        Ctl { record: 253, lo: 0, top: 127, show: Show::Names { n: 2, idx: None, names: &["OFF", "ON"], retired: None } }, // HOLD
    ] },
    // 6: SOPHIE
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 5 } }, // DCAY
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // COLR
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // METL
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // FBK
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Spct, off: false, curve: 0 } }, // SWEP
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // CRSH
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::St10, off: false, curve: 6 } }, // TUNE
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 7, idx: None, names: &["FUSE", "STAK", "SPLT", "SHRD", "PIPE", "BOOM", "KICK"], retired: None } }, // MODL
    ] },
    // 7: TB-303
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::Hz, off: false, curve: 7 } }, // CUT
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Pctc, off: false, curve: 8 } }, // RES
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // ENV
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Ms, off: false, curve: 9 } }, // DEC
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // ACC
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Ms, off: true, curve: 10 } }, // SLID
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // WAVE
        Ctl { record: 240, lo: 0, top: 100, show: Show::Unit { kind: Kind::St10, off: false, curve: 6 } }, // TUNE
    ] },
    // 8: PLAITS
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // HARM
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // TIMB
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // MORP
        Ctl { record: 257, lo: 0, top: 127, show: Show::Cents { n: 128 } }, // FINE
        Ctl { record: 260, lo: 0, top: 127, show: Show::Semis { n: 49 } }, // TUNE
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 13, idx: None, names: &["WS", "", "VA", "FM", "ADD", "SWRM", "NOIS", "PART", "STRG", "MDAL", "BD", "SD", "HH"], retired: Some(1) } }, // MODL
    ] },
    // 9: DRUM (TYPE choice 0)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::St10, off: false, curve: 11 } }, // TUNE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 12 } }, // DCAY
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // SWEP
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Ms, off: false, curve: 13 } }, // SWTM
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // CLIK
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Hz, off: false, curve: 14 } }, // CLKT
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Db, off: false, curve: 15 } }, // DRIV
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 8, idx: None, names: &["KICK", "CLAP", "SNAR", "CRSH", "CLHH", "OPHH", "RIDE", "TOM"], retired: None } }, // TYPE
        Ctl { record: 239, lo: 0, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // SHAP
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Ms, off: true, curve: 16 } }, // HOLD
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SIGH
        Ctl { record: 244, lo: 0, top: 100, show: Show::Unit { kind: Kind::Ms, off: false, curve: 17 } }, // CLKL
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // NOIS
        Ctl { record: 258, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // VEL
        Ctl { record: 253, lo: 0, top: 127, show: Show::Unit { kind: Kind::Ms, off: true, curve: 18 } }, // SWHD
        Ctl { record: 252, lo: 0, top: 127, show: Show::Unit { kind: Kind::Spct, off: false, curve: 0 } }, // CURV
    ] },
    // 10: JUNO
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Names { n: 4, idx: None, names: &["OFF", "SAW", "PULS", "BOTH"], retired: None } }, // WAVE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // PW
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SUB
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // NOIS
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Hz, off: false, curve: 19 } }, // CUT
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // RES
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // KEY
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 4, idx: None, names: &["BOOS", "FLAT", "236", "754"], retired: None } }, // HPF
        Ctl { record: 239, lo: 0, top: 120, show: Show::Unit { kind: Kind::Spct, off: false, curve: 0 } }, // ENV
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Ms, off: false, curve: 20 } }, // ATK
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Ms, off: false, curve: 21 } }, // DEC
        Ctl { record: 244, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // SUS
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 21 } }, // REL
        Ctl { record: 258, lo: 0, top: 127, show: Show::Names { n: 2, idx: None, names: &["MAN", "ENV"], retired: None } }, // PWM
        Ctl { record: 253, lo: 0, top: 127, show: Show::Names { n: 3, idx: None, names: &["16'", "8'", "4'"], retired: None } }, // RNGE
    ] },
    // 11: MONOMACHINE (ENGN choice 1)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Waves { n: 32 } }, // WAVE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Stock }, // WP
        Ctl { record: 254, lo: 0, top: 127, show: Show::Stock }, // WPM
        Ctl { record: 241, lo: 0, top: 127, show: Show::Names { n: 2, idx: None, names: &["OFF", "ON"], retired: None } }, // WPRS
        Ctl { record: 256, lo: 0, top: 127, show: Show::Names { n: 3, idx: None, names: &["OFF", "SFRQ", "PRCH"], retired: None } }, // SYNC
        Ctl { record: 257, lo: 0, top: 127, show: Show::Stock }, // SFRQ
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 5, idx: None, names: &["SID", "WAVE", "DDRW", "DENS", "VO-6"], retired: None } }, // ENGN
        Ctl { record: 252, lo: 0, top: 127, show: Show::Stock }, // TUNE
    ] },
    // 12: MONOMACHINE (ENGN choice 2)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Waves { n: 64 } }, // WAV1
        Ctl { record: 242, lo: 4, top: 120, show: Show::Stock }, // MIX
        Ctl { record: 254, lo: 0, top: 127, show: Show::Waves { n: 64 } }, // WAV2
        Ctl { record: 241, lo: 0, top: 127, show: Show::Stock }, // TIME
        Ctl { record: 256, lo: 0, top: 127, show: Show::Stock }, // BR1
        Ctl { record: 257, lo: 0, top: 127, show: Show::Stock }, // WID
        Ctl { record: 260, lo: 0, top: 127, show: Show::Stock }, // BR2
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 5, idx: None, names: &["SID", "WAVE", "DDRW", "DENS", "VO-6"], retired: None } }, // ENGN
        Ctl { record: 252, lo: 0, top: 127, show: Show::Stock }, // TUNE
    ] },
    // 13: MONOMACHINE (ENGN choice 3)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Names { n: 255, idx: Some(&PCH), names: &["-12", "-11", "-10", "-9", "-8", "2/3", "-7", "-6", "-5", "3/4", "-4", "4/5", "5/6", "-3", "-2", "-1", "OFF", "+1", "+2", "+3", "6/5", "5/4", "+4", "4/3", "+5", "+6", "+7", "3/2", "+8", "+9", "+10", "+11", "+12"], retired: None } }, // PCH2
        Ctl { record: 242, lo: 4, top: 120, show: Show::Names { n: 255, idx: Some(&PCH), names: &["-12", "-11", "-10", "-9", "-8", "2/3", "-7", "-6", "-5", "3/4", "-4", "4/5", "5/6", "-3", "-2", "-1", "OFF", "+1", "+2", "+3", "6/5", "5/4", "+4", "4/3", "+5", "+6", "+7", "3/2", "+8", "+9", "+10", "+11", "+12"], retired: None } }, // PCH3
        Ctl { record: 254, lo: 0, top: 127, show: Show::Names { n: 255, idx: Some(&PCH), names: &["-12", "-11", "-10", "-9", "-8", "2/3", "-7", "-6", "-5", "3/4", "-4", "4/5", "5/6", "-3", "-2", "-1", "OFF", "+1", "+2", "+3", "6/5", "5/4", "+4", "4/3", "+5", "+6", "+7", "3/2", "+8", "+9", "+10", "+11", "+12"], retired: None } }, // PCH4
        Ctl { record: 241, lo: 0, top: 127, show: Show::Waves { n: 64 } }, // WAVE
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 5, idx: None, names: &["SID", "WAVE", "DDRW", "DENS", "VO-6"], retired: None } }, // ENGN
        Ctl { record: 252, lo: 0, top: 127, show: Show::Stock }, // TUNE
    ] },
    // 14: MONOMACHINE (ENGN choice 4)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Stock }, // VOC1
        Ctl { record: 242, lo: 4, top: 120, show: Show::Stock }, // VOC2
        Ctl { record: 254, lo: 0, top: 127, show: Show::Names { n: 2, idx: None, names: &["OFF", "ON"], retired: None } }, // V-SW
        Ctl { record: 241, lo: 0, top: 127, show: Show::Stock }, // VOIC
        Ctl { record: 256, lo: 0, top: 127, show: Show::Names { n: 21, idx: None, names: &["-", "B", "D", "F", "G", "H", "J", "K", "L", "M", "N", "P", "R", "RR", "S", "SJ", "T", "TJ", "TH", "V", "Z"], retired: None } }, // CONS
        Ctl { record: 257, lo: 0, top: 127, show: Show::Stock }, // CLEN
        Ctl { record: 260, lo: 0, top: 127, show: Show::Stock }, // CVOL
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 5, idx: None, names: &["SID", "WAVE", "DDRW", "DENS", "VO-6"], retired: None } }, // ENGN
        Ctl { record: 252, lo: 0, top: 127, show: Show::Stock }, // TUNE
    ] },
    // 15: DRUM (TYPE choice 1)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::St10, off: false, curve: 22 } }, // TUNE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 23 } }, // DCAY
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Spct, off: false, curve: 0 } }, // TONE
        Ctl { record: 241, lo: 0, top: 127, show: Show::Names { n: 8, idx: None, names: &["1", "2", "3", "4", "5", "6", "7", "8"], retired: None } }, // CNT
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Ms10, off: false, curve: 24 } }, // SPRD
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // TAIL
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Db, off: false, curve: 25 } }, // DRIV
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 8, idx: None, names: &["KICK", "CLAP", "SNAR", "CRSH", "CLHH", "OPHH", "RIDE", "TOM"], retired: None } }, // TYPE
        Ctl { record: 239, lo: 0, top: 120, show: Show::Unit { kind: Kind::Ms10, off: false, curve: 26 } }, // SNAP
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // Q
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // HUMN
        Ctl { record: 244, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // GRP
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Spct, off: false, curve: 0 } }, // TLTN
        Ctl { record: 258, lo: 0, top: 127, show: Show::Unit { kind: Kind::Ms10, off: false, curve: 27 } }, // TATK
        Ctl { record: 253, lo: 0, top: 127, show: Show::Unit { kind: Kind::Spct, off: false, curve: 0 } }, // RAMP
        Ctl { record: 252, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // VEL
    ] },
    // 16: DRUM (TYPE choice 2)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::St10, off: false, curve: 22 } }, // TUNE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 28 } }, // DCAY
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // TONE
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // MODE
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SNAP
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // NOIS
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Db, off: false, curve: 25 } }, // DRIV
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 8, idx: None, names: &["KICK", "CLAP", "SNAR", "CRSH", "CLHH", "OPHH", "RIDE", "TOM"], retired: None } }, // TYPE
        Ctl { record: 239, lo: 0, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // WIRE
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // GLID
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // BUZZ
        Ctl { record: 244, lo: 0, top: 100, show: Show::Unit { kind: Kind::Hz, off: false, curve: 29 } }, // WTON
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Ms10, off: false, curve: 30 } }, // WATK
        Ctl { record: 258, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SIZZ
        Ctl { record: 253, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // VEL
        Ctl { record: 252, lo: 0, top: 127, show: Show::Unit { kind: Kind::Spct, off: false, curve: 0 } }, // WCHR
    ] },
    // 17: DRUM (TYPE choice 3)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::St10, off: false, curve: 22 } }, // TUNE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 31 } }, // DCAY
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Hz, off: false, curve: 32 } }, // TONE
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // BELL
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // COLR
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Ms, off: false, curve: 33 } }, // HIT
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Db, off: false, curve: 25 } }, // DRIV
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 8, idx: None, names: &["KICK", "CLAP", "SNAR", "CRSH", "CLHH", "OPHH", "RIDE", "TOM"], retired: None } }, // TYPE
        Ctl { record: 239, lo: 0, top: 120, show: Show::Names { n: 4, idx: None, names: &["808", "WIDE", "CLST", "LOW"], retired: None } }, // SET
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SWEL
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Ms, off: true, curve: 34 } }, // ATK
        Ctl { record: 244, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SNAP
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // NOIS
        Ctl { record: 258, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // DRFT
        Ctl { record: 253, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // RIVT
        Ctl { record: 252, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // VEL
    ] },
    // 18: DRUM (TYPE choice 4)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::St10, off: false, curve: 22 } }, // TUNE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 35 } }, // DCAY
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Hz, off: false, curve: 36 } }, // TONE
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // NOIS
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // COLR
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SNAP
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Db, off: false, curve: 25 } }, // DRIV
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 8, idx: None, names: &["KICK", "CLAP", "SNAR", "CRSH", "CLHH", "OPHH", "RIDE", "TOM"], retired: None } }, // TYPE
        Ctl { record: 239, lo: 0, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // HPF
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // Q
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // LOWB
        Ctl { record: 244, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // VEL
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // TOP
        Ctl { record: 258, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // DRFT
    ] },
    // 19: DRUM (TYPE choice 5)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::St10, off: false, curve: 22 } }, // TUNE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 37 } }, // DCAY
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Hz, off: false, curve: 36 } }, // TONE
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // NOIS
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // COLR
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SNAP
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Db, off: false, curve: 25 } }, // DRIV
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 8, idx: None, names: &["KICK", "CLAP", "SNAR", "CRSH", "CLHH", "OPHH", "RIDE", "TOM"], retired: None } }, // TYPE
        Ctl { record: 239, lo: 0, top: 120, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // HPF
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // Q
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // LOWB
        Ctl { record: 244, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // VEL
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // TOP
        Ctl { record: 258, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // DRFT
    ] },
    // 20: DRUM (TYPE choice 6)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::St10, off: false, curve: 22 } }, // TUNE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 31 } }, // DCAY
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Hz, off: false, curve: 32 } }, // TONE
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // BELL
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // COLR
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Ms, off: false, curve: 33 } }, // HIT
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Db, off: false, curve: 25 } }, // DRIV
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 8, idx: None, names: &["KICK", "CLAP", "SNAR", "CRSH", "CLHH", "OPHH", "RIDE", "TOM"], retired: None } }, // TYPE
        Ctl { record: 239, lo: 0, top: 120, show: Show::Names { n: 4, idx: None, names: &["808", "WIDE", "CLST", "LOW"], retired: None } }, // SET
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SWEL
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Ms, off: true, curve: 34 } }, // ATK
        Ctl { record: 244, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SNAP
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // NOIS
        Ctl { record: 258, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // DRFT
        Ctl { record: 253, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // RIVT
        Ctl { record: 252, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // VEL
    ] },
    // 21: DRUM (TYPE choice 7)
    Place { ctls: &[
        Ctl { record: 238, lo: 4, top: 120, show: Show::Unit { kind: Kind::St10, off: false, curve: 22 } }, // TUNE
        Ctl { record: 242, lo: 4, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 38 } }, // DCAY
        Ctl { record: 254, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SWEP
        Ctl { record: 241, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // TONE
        Ctl { record: 256, lo: 0, top: 127, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // SNAP
        Ctl { record: 257, lo: 0, top: 127, show: Show::Unit { kind: Kind::Bal, off: false, curve: 0 } }, // NOIS
        Ctl { record: 260, lo: 0, top: 127, show: Show::Unit { kind: Kind::Db, off: false, curve: 25 } }, // DRIV
        Ctl { record: 240, lo: 0, top: 100, show: Show::Names { n: 8, idx: None, names: &["KICK", "CLAP", "SNAR", "CRSH", "CLHH", "OPHH", "RIDE", "TOM"], retired: None } }, // TYPE
        Ctl { record: 239, lo: 0, top: 120, show: Show::Unit { kind: Kind::Ms, off: false, curve: 39 } }, // SWTM
        Ctl { record: 246, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // MODE
        Ctl { record: 250, lo: 0, top: 100, show: Show::Unit { kind: Kind::Pct, off: false, curve: 0 } }, // SHAP
        Ctl { record: 244, lo: 0, top: 100, show: Show::Names { n: 3, idx: None, names: &["LOW", "MID", "HI"], retired: None } }, // RNGE
        Ctl { record: 243, lo: 0, top: 120, show: Show::Unit { kind: Kind::Pct, off: true, curve: 0 } }, // VEL
    ] },
];
/// Machine type -> its place (a host's: its first choice's).
pub const TYPES: [(u8, u8); 11] = [(6, 0), (18, 1), (19, 2), (20, 3), (51, 4), (52, 5), (53, 6), (54, 7), (55, 8), (56, 9), (57, 10)];
pub const HOSTS: [Host; 2] = [Host { machine: 6, places: &[0, 11, 12, 13, 14] }, Host { machine: 56, places: &[9, 15, 16, 17, 18, 19, 20, 21] }];
pub const CURVES: [[i16; 17]; 72] = [
    [30, 45, 66, 98, 146, 217, 322, 478, 710, 1055, 1566, 2326, 3455, 5132, 7621, 11319, 16000],
    [0, 4, 9, 13, 17, 21, 26, 30, 34, 39, 43, 47, 51, 56, 60, 64, 68],
    [27, 446, 891, 1367, 1876, 2426, 3023, 3675, 4394, 5195, 6099, 7137, 8356, 9833, 11704, 14264, 17677],
    [5, 8, 12, 18, 27, 41, 63, 95, 145, 221, 337, 514, 782, 1192, 1816, 2767, 4000],
    [0, 4, 8, 13, 17, 21, 25, 29, 34, 38, 42, 46, 50, 54, 59, 63, 66],
    [30, 41, 56, 76, 103, 140, 191, 259, 353, 481, 654, 890, 1212, 1649, 2244, 3054, 4000],
    [-240, -210, -180, -150, -120, -90, -60, -30, 0, 30, 60, 90, 120, 150, 180, 210, 236],
    [314, 357, 406, 461, 524, 595, 677, 769, 874, 993, 1129, 1283, 1458, 1657, 1883, 2140, 2394],
    [0, 18, 33, 46, 56, 64, 71, 77, 82, 86, 89, 92, 94, 96, 98, 99, 100],
    [200, 231, 267, 309, 357, 413, 478, 552, 638, 738, 853, 986, 1140, 1318, 1524, 1762, 2000],
    [2, 25, 47, 70, 92, 115, 137, 160, 182, 205, 228, 250, 273, 295, 318, 340, 360],
    [-240, -200, -160, -130, -90, -50, -10, 20, 60, 100, 140, 180, 210, 250, 290, 330, 360],
    [5, 8, 13, 20, 32, 51, 81, 129, 206, 328, 522, 830, 1321, 2103, 3347, 5327, 8000],
    [1, 1, 2, 3, 4, 5, 7, 9, 12, 17, 23, 32, 44, 61, 83, 114, 150],
    [400, 545, 743, 1013, 1381, 1883, 2567, 3499, 4770, 6502, 8864, 12083, 1565, 2458, 3860, 6063, 9000],
    [0, 1, 3, 6, 9, 12, 14, 17, 19, 21, 22, 24, 25, 26, 28, 29, 30],
    [0, 1, 4, 9, 16, 25, 36, 49, 63, 80, 99, 120, 143, 168, 194, 223, 250],
    [0, 0, 0, 0, 1, 1, 1, 2, 2, 3, 4, 5, 6, 9, 12, 16, 20],
    [0, 2, 4, 6, 8, 9, 11, 13, 15, 17, 19, 21, 23, 25, 26, 28, 30],
    [6, 11, 20, 37, 67, 124, 229, 425, 796, 1471, 2725, 5048, 9297, 16779, 18742, 18742, 18742],
    [2, 2, 4, 6, 10, 16, 27, 43, 69, 112, 180, 291, 469, 757, 1222, 1973, 3000],
    [2, 3, 5, 8, 14, 25, 45, 79, 139, 245, 431, 760, 1338, 2357, 4151, 7312, 12000],
    [-240, -210, -180, -150, -120, -90, -60, -30, 0, 30, 60, 90, 120, 150, 180, 210, 240],
    [50, 66, 87, 114, 151, 199, 262, 345, 455, 600, 790, 1041, 1373, 1809, 2384, 3142, 4000],
    [30, 35, 40, 46, 54, 62, 72, 83, 96, 111, 128, 148, 171, 198, 229, 264, 300],
    [0, 1, 2, 5, 7, 9, 12, 14, 16, 17, 19, 21, 22, 23, 24, 26, 26],
    [150, 125, 104, 86, 72, 60, 50, 41, 34, 28, 24, 20, 16, 14, 11, 9, 8],
    [3, 4, 6, 9, 12, 17, 25, 35, 50, 71, 101, 144, 205, 291, 414, 588, 800],
    [30, 39, 51, 66, 86, 113, 147, 191, 249, 324, 423, 551, 718, 935, 1218, 1587, 2000],
    [1500, 1679, 1880, 2104, 2356, 2637, 2953, 3305, 3700, 4142, 4637, 5191, 5812, 6506, 7283, 8154, 9000],
    [3, 4, 5, 7, 10, 13, 18, 24, 32, 43, 58, 77, 80, 80, 80, 80, 80],
    [150, 198, 261, 343, 452, 596, 786, 1036, 1365, 1799, 2371, 3124, 4118, 5427, 7152, 9425, 12000],
    [2528, 2882, 3285, 3745, 4269, 4866, 5547, 6324, 7209, 8218, 9368, 10679, 12173, 13877, 15819, 18033, 20223],
    [20, 27, 38, 52, 71, 97, 133, 182, 250, 343, 470, 644, 883, 1211, 1660, 2276, 3000],
    [5, 7, 11, 16, 23, 33, 48, 70, 102, 149, 218, 318, 463, 676, 986, 1438, 2000],
    [8, 11, 14, 18, 24, 31, 41, 54, 70, 92, 121, 159, 209, 275, 360, 473, 600],
    [2510, 2862, 3262, 3719, 4239, 4832, 5509, 6280, 7158, 8160, 9302, 10604, 12088, 13780, 15709, 17907, 20082],
    [80, 102, 131, 168, 214, 274, 351, 449, 574, 735, 940, 1203, 1539, 1970, 2520, 3224, 4000],
    [40, 53, 69, 90, 119, 156, 205, 268, 352, 462, 607, 797, 1046, 1373, 1802, 2365, 3000],
    [5, 7, 9, 11, 15, 20, 26, 35, 45, 60, 79, 104, 137, 181, 238, 314, 400],
    [0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42, 45, 48],
    [300, 378, 477, 602, 760, 959, 1210, 1526, 1925, 2429, 3064, 3866, 4877, 6152, 7762, 9792, 12000],
    [0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18],
    [10, 12, 15, 18, 21, 26, 31, 37, 45, 55, 66, 80, 96, 116, 140, 170, 200],
    [16000, 14036, 12312, 10801, 9475, 8312, 7291, 6396, 5611, 4922, 4318, 3788, 3323, 2915, 2557, 2243, 2000],
    [-32, -32, -32, -32, -32, -24, -16, -8, 0, 8, 16, 24, 31, 31, 31, 31, 31],
    [0, 2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18, 20, 21, 23, 24],
    [0, 3, 5, 8, 10, 13, 15, 18, 20, 23, 25, 28, 30, 33, 35, 38, 40],
    [5, 7, 9, 12, 16, 21, 29, 38, 51, 68, 91, 122, 162, 217, 290, 388, 500],
    [5, 6, 6, 7, 8, 8, 9, 9, 10, 11, 11, 12, 13, 13, 14, 14, 15],
    [0, 20, 36, 48, 59, 67, 73, 79, 83, 86, 89, 91, 93, 94, 95, 96, 97],
    [5, 17, 30, 42, 54, 66, 79, 91, 103, 116, 128, 140, 152, 165, 177, 189, 200],
    [40, 48, 57, 68, 80, 96, 114, 136, 162, 193, 229, 273, 325, 387, 461, 549, 640],
    [500, 595, 709, 844, 1005, 1197, 1426, 1698, 2022, 2408, 2867, 3414, 4066, 4842, 5766, 6866, 8000],
    [0, 0, 2, 4, 6, 10, 14, 19, 25, 32, 40, 48, 57, 67, 78, 89, 100],
    [0, 13, 25, 38, 50, 63, 76, 88, 101, 113, 126, 139, 151, 164, 176, 189, 200],
    [20, 27, 36, 48, 64, 85, 114, 152, 204, 272, 364, 486, 650, 869, 1161, 1552, 2000],
    [200, 267, 357, 478, 638, 853, 1140, 1524, 2037, 2722, 3638, 4862, 6499, 8686, 11609, 15517, 20000],
    [1, 2, 3, 6, 10, 18, 32, 58, 104, 185, 331, 591, 1056, 1886, 3369, 6019, 10000],
    [0, 7, 13, 20, 26, 33, 40, 46, 53, 60, 66, 73, 79, 86, 93, 99, 105],
    [110, 125, 143, 163, 186, 212, 241, 275, 314, 358, 408, 465, 530, 604, 688, 785, 880],
    [60, 71, 85, 101, 121, 144, 171, 204, 243, 289, 344, 410, 488, 581, 692, 824, 960],
    [-6, -4, -1, 1, 4, 6, 9, 11, 14, 16, 19, 21, 24, 26, 29, 31, 34],
    [20, 24, 28, 34, 40, 48, 57, 68, 81, 96, 115, 137, 163, 194, 231, 275, 320],
    [0, 3, 6, 9, 13, 16, 19, 22, 25, 28, 31, 35, 38, 41, 44, 47, 50],
    [26, 35, 46, 62, 83, 111, 148, 198, 265, 354, 473, 632, 845, 1129, 1509, 2017, 2600],
    [30, 45, 66, 98, 146, 217, 322, 478, 710, 1055, 1566, 2326, 3455, 5132, 7621, 11319, 16000],
    [1, 2, 3, 5, 8, 14, 23, 39, 65, 110, 186, 313, 528, 891, 1502, 2532, 4000],
    [2, 3, 6, 10, 17, 29, 50, 86, 146, 250, 428, 731, 1251, 2138, 3657, 6253, 10000],
    [1, 2, 2, 4, 6, 9, 14, 21, 32, 50, 78, 120, 185, 286, 442, 683, 1000],
    [-10, -9, -8, -7, -7, -6, -5, -5, -4, -3, -3, -2, -2, -2, -1, -1, 0],
    [0, 12, 25, 38, 50, 62, 75, 88, 100, 112, 125, 138, 150, 162, 175, 188, 198],
];
pub const GLID: [[u16; 128]; 2] = [
    [0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 23, 24, 26, 28, 30, 32, 35, 38, 40, 43, 47, 50, 54, 58, 62, 67, 72, 78, 83, 90, 96, 104, 111, 120, 129, 139, 149, 160, 172, 185, 199, 214, 230, 248, 266, 286, 308, 331, 356, 383, 411, 442, 476, 511, 550, 591, 636, 683, 735, 790, 849, 913, 982, 1144, 1369, 1639, 1961, 2347, 2809, 3362, 4024, 4816, 5764, 6898, 8255, 9880, 10118, 10142, 10169, 10203, 10243, 10290, 10347, 10416, 10498, 10596, 10713, 10853, 11021, 11222, 11462, 11750, 12095, 12507, 13000],
    [0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 7, 7, 7, 8, 9, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 22, 23, 25, 27, 27, 29, 32, 34, 37, 40, 43, 46, 50, 54, 58, 63, 68, 74, 79, 86, 93, 100, 100, 108, 117, 126, 136, 147, 158, 171, 185, 200, 215, 233, 251, 271, 293, 316, 341, 369, 369, 398, 430, 464, 501, 541, 584, 631, 681, 736, 794, 858, 926, 1000, 1209, 1463, 1769, 2139, 2139, 2587, 3129, 3784, 4577, 5535, 6694, 8096, 9791, 10118, 10143, 10173, 10209, 10253, 10306, 10371, 10448, 10542, 10542, 10655, 10793, 10959, 11159, 11402, 11696, 12051, 12481, 13000],
];
pub const PCH: [u8; 128] = [0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 7, 7, 7, 7, 8, 8, 8, 9, 9, 9, 9, 10, 10, 10, 10, 11, 11, 11, 11, 12, 12, 12, 12, 13, 13, 13, 13, 14, 14, 14, 14, 15, 15, 15, 15, 16, 16, 16, 17, 17, 17, 17, 18, 18, 18, 18, 19, 19, 19, 19, 20, 20, 20, 20, 21, 21, 21, 21, 22, 22, 22, 22, 23, 23, 23, 23, 24, 24, 24, 25, 25, 25, 25, 26, 26, 26, 26, 27, 27, 27, 27, 28, 28, 28, 28, 29, 29, 29, 29, 30, 30, 30, 30, 31, 31, 31, 31, 32, 32, 32, 32, 32];
pub const FLIST: [u8; 128] = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 6, 6, 6, 6, 6, 7, 7, 7, 7, 7, 7, 8, 8, 8, 8, 8, 9, 9, 9, 9, 9, 10, 10, 10, 10, 10, 10, 11, 11, 11, 11, 11, 12, 12, 12, 12, 12, 13, 13, 13, 13, 13, 13, 14, 14, 14, 14, 14, 15, 15, 15, 15, 15, 16, 16, 16, 16, 16, 16, 17, 17, 17, 17, 17, 18, 18, 18, 18, 18, 19, 19, 19, 19, 19, 19, 20, 20, 20, 20, 20, 21, 21, 21, 21, 21, 22, 22, 22, 22, 22, 22, 23, 23, 23, 23, 23];
