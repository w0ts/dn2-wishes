// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Where two or more kept projects differ from the first one: byte ranges with what each holds. No connection.
fn main() {
    let files: Vec<String> = std::env::args().skip(1).collect();
    let all: Vec<_> = files.iter().map(|f| obclient::recall::Project::from_inner(std::fs::read(f).expect(f)).expect(f)).collect();
    let a = all[0].image();
    for (f, p) in files.iter().zip(&all).skip(1) {
        let b = p.image();
        let mut runs: Vec<(usize, usize)> = Vec::new();
        for i in (0..a.len().min(b.len())).filter(|&i| a[i] != b[i]) {
            match runs.last_mut() {
                Some(r) if i - r.1 <= 64 => r.1 = i,
                _ => runs.push((i, i)),
            }
        }
        println!("{f}: lengths {} {}, {} bytes in {} ranges", a.len(), b.len(), (0..a.len()).filter(|&i| a[i] != b[i]).count(), runs.len());
        for (s, e) in runs.iter().take(12).chain(runs.iter().rev().take(4).rev()) {
            let n = (e - s + 1).min(12);
            println!("  {s}..{e} ({})  {:02x?}  {:02x?}", e - s + 1, &a[*s..s + n], &b[*s..s + n]);
        }
    }
}
