//! Token admission for a single model slot. Counts come from the model tokenizer.
#![forbid(unsafe_code)]

pub mod agents;

pub const CONTEXT: usize = 4096;
pub const OUTPUT: usize = 768;
pub const MAX_EVIDENCE: usize = 2048;

/// Reserve output first. Never truncate a span or discard required instructions.
pub fn evidence_budget(rendered_input: usize) -> Option<usize> {
    let available = CONTEXT.checked_sub(OUTPUT)?.checked_sub(rendered_input)?;
    Some(available.min(MAX_EVIDENCE))
}

/// Accept complete spans in retrieval order. Counts include citation delimiters.
pub fn select_spans(budget: usize, spans: &[usize]) -> Vec<usize> {
    let mut remaining = budget;
    let mut selected = Vec::new();
    for (index, &size) in spans.iter().enumerate() {
        if size > 0 && size <= remaining {
            remaining -= size;
            selected.push(index);
        }
    }
    selected
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn default_profile_and_cap() {
        assert_eq!(evidence_budget(512 + 256 + 512), Some(2048));
        assert_eq!(evidence_budget(0), Some(2048));
    }

    #[test]
    fn full_context_and_overflow() {
        assert_eq!(evidence_budget(3328), Some(0));
        assert_eq!(evidence_budget(3329), None);
        assert_eq!(evidence_budget(usize::MAX), None);
    }

    #[test]
    fn skip_oversized_spans_without_losing_later_matches() {
        let sizes = [usize::MAX, 2, 0, 4, 1];
        assert_eq!(select_spans(3, &sizes), vec![1, 4]);
        assert!(select_spans(0, &sizes).is_empty());
    }
}
