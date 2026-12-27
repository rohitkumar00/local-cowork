#![forbid(unsafe_code)]

use local_cowork::{evidence_budget, select_spans, OUTPUT};
use std::process::ExitCode;

fn run() -> Result<(), &'static str> {
    let mut args = std::env::args().skip(1);
    if args.next().as_deref() != Some("budget") {
        return Err("usage: local-cowork budget INPUT_TOKENS [SPAN_TOKENS ...]");
    }
    let counts = args
        .map(|arg| arg.parse::<usize>())
        .collect::<Result<Vec<_>, _>>()
        .map_err(|_| "expected nonnegative integer token counts")?;
    let (&input, spans) = counts.split_first().ok_or("missing input count")?;
    let budget = evidence_budget(input).ok_or("input exceeds context after output reserve")?;
    let selected = select_spans(budget, spans);
    println!("output={OUTPUT} evidence_limit={budget} selected_indices={selected:?}");
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(message) => {
            eprintln!("{message}");
            ExitCode::FAILURE
        }
    }
}
