// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! MATRIX EDIT (command 88) on the WISHES EDIT worker: LIST a track's live routes, and send one route edit then LIST
//! until its ticket's reason is back (the DN2 applies an edit in its UI pass, so the first LIST may not have it yet).

use super::{WeditDriver, MAX_READ_TRIES, READ_RETRY_GAP};
use std::time::Duration;
use wishmidi::live::LiveRequest;
use wishmidi::mxedit::{self, MxEdit, MxList, Ticket, NO_GEN_CHECK};
use wishmidi::LiveWire;

/// After an edit, LIST again after this, at most [`RESULT_TRIES`] times, until the ticket's reason is in.
pub const RESULT_GAP: Duration = Duration::from_millis(40);
pub const RESULT_TRIES: u32 = 8;

impl WeditDriver {
    pub fn set_mx_msg(&mut self, m: impl Into<String>) {
        let m = m.into();
        if self.view.mx_msg != m {
            self.view.mx_msg = m;
            self.touch();
        }
    }

    /// LIST one track (0..=15) into the view; status 5 is asked again.
    pub fn mx_list<W: LiveWire>(&mut self, w: &mut W, track: u8) -> Result<(), String> {
        for _ in 0..MAX_READ_TRIES {
            let r = self.ask(w, |s| LiveRequest::mx_list(s, track))?;
            match r.status {
                0 => {
                    let l = MxList::decode(&r.data).ok_or("DN2: MATRIX EDIT LIST answer malformed")?;
                    let t = l.track as usize;
                    if t < 16 && self.view.mx[t].as_ref() != Some(&l) {
                        self.view.mx[t] = Some(l);
                        self.touch();
                    }
                    return Ok(());
                }
                5 => (self.pause)(READ_RETRY_GAP),
                s => return Err(mxedit::status_text(s)),
            }
        }
        Err(format!("DN2: T{}'s routes are still being read after {MAX_READ_TRIES} tries", track + 1))
    }

    /// One edit, checked against the last LIST's generation; then LIST until its reason comes back.
    pub fn mx_edit<W: LiveWire>(&mut self, w: &mut W, track: u8, e: MxEdit) {
        let gen = self.view.mx.get(track as usize).and_then(|l| l.as_ref()).map_or(NO_GEN_CHECK, |l| l.gen);
        let ticket = match self.ask(w, |s| LiveRequest::mx_edit(s, track, e, gen)) {
            Ok(r) if r.status == 0 => match Ticket::decode(&r.data) {
                Some(t) => t,
                None => return self.set_mx_msg("DN2: MATRIX EDIT answer malformed"),
            },
            Ok(r) => return self.set_mx_msg(mxedit::status_text(r.status)),
            Err(e) => return self.set_mx_msg(e),
        };
        for _ in 0..RESULT_TRIES {
            (self.pause)(RESULT_GAP);
            if let Err(e) = self.mx_list(w, track) {
                return self.set_mx_msg(e);
            }
            let reason = self.view.mx[track as usize].as_ref().and_then(|l| l.reason(ticket.ticket));
            if let Some(r) = reason {
                let text = if r == 0 { String::new() } else { format!("T{}: route not changed: {}", track + 1, mxedit::reason_text(r)) };
                return self.set_mx_msg(text);
            }
        }
        self.set_mx_msg(format!("T{}: the DN2 has not applied the route edit yet", track + 1));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;
    use wishmidi::frame::{self, Reply};
    use wishmidi::Error;

    /// A unit holding one route list: LIST answers it, an edit is applied at the second LIST after it.
    struct Unit {
        routes: Vec<[u8; 4]>,
        gen: u8,
        result: Option<(u8, u8)>,
        lists_until_applied: u32,
        pending: Option<(u8, MxEdit)>,
        sent: RefCell<Vec<Vec<u8>>>,
    }

    impl Unit {
        fn list(&self) -> Vec<u8> {
            let mut d = vec![1, 0, 2, self.gen, 0, 0, 0, 0, 0, 0];
            let (t, r) = self.result.unwrap_or((0, 0));
            d.extend([t, r]);
            d.extend([0u8; 14]);
            d.push(self.routes.len() as u8);
            d.extend(self.routes.iter().flatten());
            d
        }
    }

    impl LiveWire for Unit {
        fn exchange_live(&mut self, req: &LiveRequest) -> Result<Option<Reply>, Error> {
            let b = frame::unpack7(&req.bytes()[6..req.bytes().len() - 1]);
            self.sent.borrow_mut().push(b[3..].to_vec());
            let seq = u16::from_be_bytes([b[0], b[1]]);
            let data = match b[3] {
                0 => {
                    if let Some((t, e)) = self.pending {
                        if self.lists_until_applied == 0 {
                            if let MxEdit::Add { src, dest, depth } = e {
                                let d = depth.to_be_bytes();
                                self.routes.push([src, dest, d[0], d[1]]);
                            }
                            self.gen += 1;
                            self.result = Some((t, 0));
                            self.pending = None;
                        } else {
                            self.lists_until_applied -= 1;
                        }
                    }
                    self.list()
                }
                op => {
                    let e = match op {
                        1 => MxEdit::Add { src: b[5], dest: b[6], depth: u16::from_be_bytes([b[7], b[8]]) },
                        _ => MxEdit::Remove { src: b[5], dest: b[6] },
                    };
                    self.pending = Some((9, e));
                    vec![1, op, 9, 1, b[4]]
                }
            };
            Ok(Some(Reply { seq, cmd: mxedit::CMD_MXEDIT, status: 0, data }))
        }
    }

    fn unit() -> Unit {
        Unit { routes: vec![[0x40, 30, 0x48, 0]], gen: 4, result: None, lists_until_applied: 1, pending: None, sent: RefCell::new(Vec::new()) }
    }

    #[test]
    fn a_list_fills_the_view() {
        let mut d = WeditDriver::with_pause(|_| {});
        let mut u = unit();
        d.mx_list(&mut u, 2).unwrap();
        let l = d.view().mx[2].clone().unwrap();
        assert_eq!((l.gen, l.routes.len()), (4, 1));
        assert!(l.routes[0].first);
    }

    #[test]
    fn an_add_carries_the_lists_gen_and_waits_for_its_reason() {
        let mut d = WeditDriver::with_pause(|_| {});
        let mut u = unit();
        d.mx_list(&mut u, 2).unwrap();
        d.mx_edit(&mut u, 2, MxEdit::Add { src: 1, dest: 40, depth: 0x5000 });
        let sent = u.sent.borrow().clone();
        assert_eq!(sent[1], [1, 2, 1, 40, 0x50, 0, 4], "ADD with the LIST's gen 4");
        assert_eq!(sent.len(), 4, "LIST, ADD, then LIST until applied (twice)");
        assert_eq!(d.view().mx[2].as_ref().unwrap().routes.len(), 2);
        assert_eq!(d.view().mx_msg, "");
    }
}
