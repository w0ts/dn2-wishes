// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The question before every write to the DN2's project or +Drive (KIT SAVE / LOAD, PRESET SAVE). A write has one or two
//! steps: the plain question, and, when the target is in use, a second explicit "Overwrite 'OLD'?". Only the last yes
//! sends the write, with the OVERWRITE flag when there was a second step. No answer, Cancel or Esc sends nothing.

use crate::theme;
use crate::wedit_io::kit::KitWrite;
use egui::RichText;

/// One question.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Step {
    pub title: String,
    pub body: String,
    /// The yes button's text.
    pub yes: String,
    /// The second, overwriting step (drawn in the warning colour).
    pub overwrite: bool,
}

/// What the User is being asked, and the write that follows the last yes.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Flow {
    steps: Vec<Step>,
    at: usize,
    write: KitWrite,
    /// Frames this question has been drawn (the click that opened it must not close it).
    shown: u32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Answer {
    Waiting,
    Yes,
    No,
}

impl Flow {
    /// `write` is built with its OVERWRITE flag already as `overwrite_step.is_some()` says (see the constructors).
    pub fn new(first: Step, overwrite_step: Option<Step>, write: KitWrite) -> Self {
        Flow { steps: std::iter::once(first).chain(overwrite_step).collect(), at: 0, write, shown: 0 }
    }

    pub fn step(&self) -> &Step {
        &self.steps[self.at]
    }

    pub fn steps(&self) -> usize {
        self.steps.len()
    }

    /// The User said yes: the next question, or, after the last one, the write to send.
    pub fn yes(&mut self) -> Option<KitWrite> {
        if self.at + 1 < self.steps.len() {
            self.at += 1;
            self.shown = 0;
            None
        } else {
            Some(self.write.clone())
        }
    }
}

/// Draws the question over the app; the answer of this frame.
pub fn show(ctx: &egui::Context, flow: &mut Flow) -> Answer {
    // the release of the click that opened (or advanced) the question lands on the backdrop in its first frame
    let fresh = flow.shown == 0;
    flow.shown += 1;
    let step = flow.step();
    let mut answer = Answer::Waiting;
    let modal = theme::modal(egui::Modal::new(egui::Id::unique("kit-confirm")), ctx).show(ctx, |ui| {
        theme::inside(ui);
        ui.set_width(360.0);
        let color = if step.overwrite { theme::WARN } else { theme::TEXT };
        ui.label(RichText::new(&step.title).size(15.0).strong().color(color));
        ui.add_space(6.0);
        ui.add(egui::Label::new(RichText::new(&step.body).size(12.5).color(theme::DIM)).wrap());
        ui.add_space(10.0);
        ui.horizontal(|ui| {
            if ui.button(RichText::new(&step.yes).color(color)).clicked() {
                answer = Answer::Yes;
            }
            if ui.button("Cancel").clicked() {
                answer = Answer::No;
            }
        });
    });
    if modal.should_close() && !fresh {
        answer = Answer::No;
    }
    answer
}

/// "A05" for pattern `n` (0..127): bank letter, number 1..16.
pub fn pattern_code(n: u16) -> String {
    format!("{}{:02}", (b'A' + (n / 16).min(7) as u8) as char, n % 16 + 1)
}

/// "C017" for library kit `i` (0..1023).
pub fn library_code(i: u16) -> String {
    format!("{}{:03}", (b'A' + (i / 128).min(7) as u8) as char, i % 128 + 1)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn step(t: &str, overwrite: bool) -> Step {
        Step { title: t.into(), body: String::new(), yes: "Save".into(), overwrite }
    }

    fn write() -> KitWrite {
        KitWrite::KitLoad { where_: 1, source: 3, base_pattern: 0, label: "ok".into() }
    }

    #[test]
    fn the_write_goes_only_after_the_last_yes() {
        let mut one = Flow::new(step("Q", false), None, write());
        assert_eq!(one.yes(), Some(write()));
        let mut two = Flow::new(step("Q", false), Some(step("Overwrite?", true)), write());
        assert_eq!(two.steps(), 2);
        assert_eq!(two.yes(), None, "the first yes only asks the overwrite question");
        assert!(two.step().overwrite);
        assert_eq!(two.yes(), Some(write()));
    }

    #[test]
    fn slot_codes() {
        assert_eq!((pattern_code(0).as_str(), pattern_code(4).as_str(), pattern_code(127).as_str()), ("A01", "A05", "H16"));
        assert_eq!((library_code(0).as_str(), library_code(130).as_str(), library_code(1023).as_str()), ("A001", "B003", "H128"));
    }
}
