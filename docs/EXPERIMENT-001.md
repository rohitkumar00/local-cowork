# Experiment 001 | How much evidence fits a useful answer?

On 2026-12-27, Python 3.14 and SQLite 3.50.4 with FTS5 ran on the development M2. Reproduce from the repository root with `python3 evals/retrieval.py`. The experiment uses only synthetic files. No language model was involved.

For each question, measure the fraction of labeled lines in the top k hits, then average across questions. Seven distinct prompts have labels after excluding two cases without evidence and deduplicating the approval pair. Rank with BM25 over Porter-stemmed words. Compare indexing individual lines with prefixing each body line with the filename and first line.

| Indexed text | Recall at 2 | Recall at 5 |
|---|---:|---:|
| Line alone | 50.00% | 100.00% |
| Filename, heading or CSV header, and line | 64.29% | 100.00% |

The prefix helped the paid-spend and untrusted-note questions. Both versions missed the approved date in the first two results. Keep five candidates for now. Count actual prompt tokens before sending them. When evidence cannot fit, split the task or report the gap.

The folder is tiny, and some lines are near duplicates. This measures retrieval coverage only. Next, add unrelated projects with conflicting dates and paraphrases, then measure rejected distractors, evidence recall and prompt size on unseen folders. Evaluate final answer accuracy separately.
