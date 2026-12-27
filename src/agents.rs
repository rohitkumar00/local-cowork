//! Sequential role scheduling for a single inference slot. No role can commit a write.
use std::time::{Duration, Instant};

const TIME_LIMIT: Duration = Duration::from_secs(60);
const MAX_CALLS: usize = 4;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Route {
    Direct,
    // An explicit experiment for two independent questions.
    Specialists,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Role {
    Direct,
    Evidence(usize),
    Synthesize,
    Repair,
}

#[derive(Debug, PartialEq, Eq)]
pub enum Stop {
    Cancelled,
    Deadline,
    CallLimit,
    InvalidEvidence,
    NeedsReview,
    WorkerFailure,
}

/// The adapter owns the task, model, scoped evidence and tokenizer.
/// Enforce the deadline during generation and bound each result before returning it.
pub trait Worker {
    type Packet;
    fn cancelled(&self) -> bool;
    fn generate(
        &mut self,
        role: Role,
        inputs: &[Self::Packet],
        deadline: Instant,
    ) -> Result<Self::Packet, Stop>;
    fn valid_evidence(&self, branch: usize, packet: &Self::Packet) -> bool;
    fn verified(&self, draft: &Self::Packet) -> bool;
}

/// Returns only a candidate for preview. Approval lives outside the model loop.
pub fn preview<W: Worker>(worker: &mut W, route: Route) -> Result<W::Packet, Stop> {
    let deadline = Instant::now() + TIME_LIMIT;
    let mut calls = 0;
    let guard = |w: &W| {
        if w.cancelled() {
            Err(Stop::Cancelled)
        } else if Instant::now() >= deadline {
            Err(Stop::Deadline)
        } else {
            Ok(())
        }
    };
    let mut call = |w: &mut W, role: Role, inputs: &[W::Packet]| {
        guard(w)?;
        if calls >= MAX_CALLS {
            return Err(Stop::CallLimit);
        }
        calls += 1;
        let result = w.generate(role, inputs, deadline)?;
        guard(w)?;
        Ok(result)
    };

    let mut draft = match route {
        Route::Direct => call(worker, Role::Direct, &[])?,
        Route::Specialists => {
            let mut facts = Vec::with_capacity(2);
            for index in 0..2 {
                let packet = call(worker, Role::Evidence(index), &[])?;
                if !worker.valid_evidence(index, &packet) {
                    return Err(Stop::InvalidEvidence);
                }
                facts.push(packet);
            }
            call(worker, Role::Synthesize, &facts)?
        }
    };
    if !worker.verified(&draft) {
        draft = call(worker, Role::Repair, &[draft])?;
        if !worker.verified(&draft) {
            return Err(Stop::NeedsReview);
        }
    }
    guard(worker)?;
    Ok(draft)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Default)]
    struct Fake {
        calls: Vec<Role>,
        bad_evidence: bool,
        reject: bool,
        cancelled: bool,
    }

    impl Worker for Fake {
        type Packet = Role;

        fn cancelled(&self) -> bool {
            self.cancelled
        }

        fn generate(&mut self, role: Role, inputs: &[Role], _: Instant) -> Result<Role, Stop> {
            match role {
                Role::Direct | Role::Evidence(_) => assert!(inputs.is_empty()),
                Role::Synthesize => assert_eq!(inputs, &[Role::Evidence(0), Role::Evidence(1)]),
                Role::Repair => assert_eq!(inputs.len(), 1),
            }
            self.calls.push(role);
            Ok(role)
        }

        fn valid_evidence(&self, _: usize, _: &Role) -> bool {
            !self.bad_evidence
        }

        fn verified(&self, _: &Role) -> bool {
            !self.reject
        }
    }

    #[test]
    fn simple_task_uses_one_call() {
        let mut worker = Fake::default();
        assert_eq!(preview(&mut worker, Route::Direct), Ok(Role::Direct));
        assert_eq!(worker.calls, vec![Role::Direct]);
    }

    #[test]
    fn specialists_are_isolated_and_merge_once() {
        let mut worker = Fake::default();
        let result = preview(&mut worker, Route::Specialists);
        assert_eq!(result, Ok(Role::Synthesize));
        assert_eq!(worker.calls.len(), 3);
    }

    #[test]
    fn failed_review_stops_after_one_repair() {
        let mut worker = Fake {
            reject: true,
            ..Fake::default()
        };
        let result = preview(&mut worker, Route::Specialists);
        assert_eq!(result, Err(Stop::NeedsReview));
        assert_eq!(worker.calls.len(), MAX_CALLS);
        assert_eq!(worker.calls.last(), Some(&Role::Repair));
    }

    #[test]
    fn invalid_evidence_stops_before_synthesis() {
        let mut worker = Fake {
            bad_evidence: true,
            ..Fake::default()
        };
        let result = preview(&mut worker, Route::Specialists);
        assert_eq!(result, Err(Stop::InvalidEvidence));
        assert_eq!(worker.calls.len(), 1);
    }

    #[test]
    fn cancellation_prevents_work() {
        let mut worker = Fake {
            cancelled: true,
            ..Fake::default()
        };
        assert_eq!(preview(&mut worker, Route::Direct), Err(Stop::Cancelled));
        assert!(worker.calls.is_empty());
    }
}
