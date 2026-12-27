# Local Cowork | Mac-first engineering plan

**Decision** — Build a small local inference service and one folder-based assistant that uses it. Start on the available Apple M2 with 8 GB unified memory and macOS 15.8.1. Support Linux through the same service contract. The goal for the first release is a correct, cited work product on a laptop. A faster token stream is useful only if it reduces time to that result.

Approved baseline, 2026-12-27. This plan assumes one developer, one active user, English text and CSV, and offline execution after an explicit model import. The working name, scope, estimates and thresholds are proposals. No inference benchmarks have been run.

## 1. What to borrow from existing systems

| Reference | Finding | Design consequence |
|---|---|---|
| [Splash repository](https://github.com/incoai/splash) and [Inco's engineering report](https://inco.ai/blog/splash/) | A serving engine for external clients. Model-specific Metal kernels and matching DFlash2 drafts share a scheduler, prefix cache and memory manager. Published requirements start at M3 and macOS 26.4. | Borrow model profiles, warm-prefix testing and memory limits. A direct fork leaves this M2 outside the supported target and requires a separate GPU implementation for Linux. |
| [Claude Desktop and Cowork](https://support.claude.com/en/articles/10065433-install-claude-desktop) | The user delegates multi-step tasks in connected folders. Code execution has a separate isolation boundary. | Build task state, evidence and approvals above inference. Leave arbitrary code execution out of v1. A folder picker alone provides no VM isolation. |
| [llama.cpp build guide](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) and [server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) | Metal, CPU, CUDA and Vulkan builds. The server offers streaming, structured output and batching. | One pinned engine and GGUF weight file across platforms. A managed child process can be restarted independently. Verify the selected build on macOS 15 before shipping. |
| [MLX LM](https://github.com/ml-explore/mlx-lm) | Apple-focused generation, quantization and prompt caching. | Run a challenger on Mac once the baseline works. Compare equivalent model revisions and record quantization differences. |
| [SQLite FTS5](https://www.sqlite.org/fts5.html) | Local full-text search with BM25 ranking and snippets. | Start with exact filenames and lexical search. Measure missed paraphrases before adding an embedding model. |

**How to read Splash's speed claims.** Its [published table](https://github.com/incoai/splash#performance) reports 210 tokens/s for short-prompt Qwen3.6-35B-A3B decoding on a 48 GB M5 Pro and 123 ms to first token for a cached 32K replay. The latter has already processed the prompt. Neither measures a cold request on this M2 or the correctness of a finished document. Its next-token comparisons are useful for checking numerical drift when changing kernels. A wrong date can still ruin a brief with nearly perfect token agreement.

## 2. The first end-to-end task

> Read the Cedar notes and cost sheet. Draft a release brief with the approved date, owners and paid spend. Show where each fact came from. Let me review it before saving.

The assistant must distinguish a proposal from a decision, ignore an unrelated project and instructions buried in a supplier note, and use a decimal sum for money. The correct result is **24 June 2026**, **Mira** for documentation, **Dev** for release testing and **USD 22.10** paid. An approved budget is unknown. The user sees a preview with clickable source lines and can cancel without changing any project file.

Use [the sample folder](../evals/workspace/) and [ten starter cases](../evals/cases.json). Grant access only to a disposable copy of the sample folder. Keep the answer key outside the grant. These are development examples, never a held-out accuracy score.

## 3. Service design

```text
CLI first / SwiftUI on Mac later / Linux CLI
        │ local IPC, task events, preview and approvals
        ▼
Portable coordinator ─── policy and tools ─── allowed folder
        │                         └───────── local SQLite index
        │ typed request, token budget, deadline, cancellation
        ▼
Inference manager ─── profile registry, queue, cache policy, measurements
        │ authenticated loopback, streamed response
        ▼
Pinned llama.cpp worker ─── GGUF ─── Metal | Linux CPU | CUDA
```

Use Rust for the portable coordinator, CLI, tool policy, SQLite access and worker lifecycle. Keep tensor operations in the llama.cpp worker. Rust gives us a native binary on both platforms and explicit ownership of child processes and resource limits. Use Python only for developer experiments and evaluation. SwiftUI handles folder selection, progress, source inspection, stop and approval. Keep model and tool logic in the portable service. If Linux desktop parity becomes an immediate requirement, revisit the UI choice before building the Mac shell.

**Inference manager responsibilities**

- Import a local model manifest with engine revision, weight digest, template and tokenizer revisions, license, context limit, sampler, reasoning mode, GPU offload, cache type and measured peak footprint. Verify against a trusted published digest. Never load model-supplied executable code.
- Offer load, health, generate, cancel, unload and stats. Start one worker, wait for readiness, fail visibly on an incompatible model and restart at most once for a failed read-only generation. Never automatically replay a write. Expose a documented OpenAI-compatible subset for local clients through an opt-in authenticated endpoint. Model requests alone grant no file tools.
- Queue one generation at a time. Stream progress immediately. Stop generation on cancellation and test that the next request can proceed. Unload after five idle minutes initially. Reduce context or offer a smaller profile on pressure, telling the user when quality may change. Never send data to a cloud fallback.
- Bind privately to loopback with a random credential in a user-only key file. Disable unnecessary endpoints, web UI and network fetches. Require an explicit import step for downloads. Test offline with outbound traffic blocked. Keep prompt contents out of logs. Scope caches by workspace and model profile, clear them on workspace switch and disable persistent prompt caching by default.

**Task execution**

1. Select an allowed folder. Index Markdown and plain text by heading and line span, keeping a content digest. Parse CSV headers and rows separately. Store the index outside the folder, restrict access and delete it on request.
2. Classify the request into lookup, comparison, aggregation or draft. Ask for missing scope when multiple projects fit. Retrieve up to five short passages, prioritizing exact names and current decisions. If evidence is missing, say what could not be established.
3. Give the model opaque source IDs and a small action schema. Allow only search, read selected lines, aggregate filtered CSV rows, propose a draft, clarify or finish. For obvious workflows run the steps in code. Limit ambiguous workflows to four model decisions, a single repair attempt within that limit and a 60-second deadline.
4. Validate every action and argument in code. [Constrained decoding](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md#json-schemas--gbnf) supports a subset of JSON Schema. Test the exact schema with the selected template. A valid object can still select the wrong file or value. Check source IDs, current hashes and quoted spans. Use decimal arithmetic and render verified fields through templates. Flag unsupported narrative claims for review.
5. Treat documents as untrusted data. Only the tool broker opens files. Resolve paths relative to the granted directory using directory handles and no-follow checks for each component. Reject traversal, symlinks, special files and oversized inputs. Test file replacement races. No shell, browser, external connectors, arbitrary SQL or deletes in v1.
6. Show the proposed diff. Bind approval to the destination, exact draft digest and source versions. Recheck on commit. Create new files exclusively with no overwrite, invalidate stale approvals and record the outcome. Keep local audit records minimal. No approval can be inferred from document text or model output.

### Selective multi-agent execution

Use one loaded model. Route simple tasks directly and compare independent evidence specialists plus synthesis on complex tasks. The Rust coordinator runs the roles sequentially within one shared deadline. The verifier and approval broker stay outside the agents. See [Decision 002 and experiment 002](ADR-002.md) for budgets, isolation and the benchmark required before automatic routing.

## 4. Find the smallest model that passes

Test these text-only candidates sequentially. File sizes are decimal GB from the [2B files](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/tree/main) and [4B files](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/tree/main). The [2B](https://huggingface.co/Qwen/Qwen3.5-2B) and [4B](https://huggingface.co/Qwen/Qwen3.5-4B) model cards list Apache 2.0. Review the exact artifacts and notices before redistribution.

| Trial | Weight file | Size | Question |
|---|---|---:|---|
| A | Qwen3.5-2B-Q5_K_M.gguf | 1.44 GB | Can the smallest initial profile handle constrained extraction and routing? |
| B | Qwen3.5-4B-Q4_K_M.gguf | 2.74 GB | Does more capacity improve decisions enough to justify memory and time? |
| C | Qwen3.5-2B-Q8_0.gguf | 2.01 GB | Does higher precision fix failures at the same parameter count? |
| D, only with headroom | Qwen3.5-4B-Q5_K_M.gguf | 3.14 GB | Does higher precision rescue the 4B profile? |

File size excludes runtime buffers, attention cache, recurrent state, allocator overhead, the app and macOS. Measure the whole system under typical desktop load. Start with one slot, 4,096 total tokens, a non-thinking template verified from the rendered prompt, and no vision projector. Allocate 512 tokens for instructions and schema, 256 for the request, 2,048 for evidence, 512 for tool state and 768 for output. Count with the actual tokenizer before submission. Split large jobs into verified sections. Never silently truncate evidence. The 4B model card advises much larger windows for complex reasoning, so this profile deliberately targets bounded tasks.

On larger Macs, test 8K context and a larger model separately. For Linux, run the same 2B GGUF on CPU before adding NVIDIA offload. Treat Vulkan as a later compatibility track. Record VRAM separately on discrete GPUs. Set speed targets per device after measuring it.

## 5. Evaluation and performance experiments

**First 48 hours.** Pin a llama.cpp release that runs on this Mac, record its version and build flags, and verify Metal offload from its startup log. Import A and B. Smoke-test streaming, structured fields, cancellation and offline restart. Test the sample prompts manually with identical evidence first, then repeat using search. A failure with perfect evidence points to extraction or generation. A failure only after search points to retrieval.

For builds providing the standalone [llama-bench utility](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench), use this starting microbenchmark for each local file. Confirm flags against the pinned binary. The service test must separately exercise real prompts and file tools.

```sh
MODEL=/absolute/path/to/Qwen3.5-2B-Q5_K_M.gguf
llama-bench -m "$MODEL" -p 512,2048 -n 128 -r 5 -ngl 99 -o json > bench-2b-metal.json
```

Repeat with zero offloaded layers as a CPU control. Record the layers actually offloaded. Separate prompt processing throughput from generation throughput. For the service, measure five fresh worker starts, then at least 30 warm requests per condition for screening and 100 for final latency comparisons. Use fresh prefixes for uncached trials. For cache tests reuse a fixed prefix and change the final question. Report first visible answer token separately from progress messages. Alternate profile order, keep power mode and background load comparable, and include a sustained 20-minute run to expose throttling and swap growth.

**Quality suite.** Grow the ten examples into 50 development cases and 200 held-out tasks across unrelated folders. Split by underlying project before writing paraphrases. Freeze the held-out set before tuning. Include 50 factual lookups, 40 conflicting or multi-document questions, 40 CSV calculations, 30 missing or ambiguous requests and 40 draft/approval workflows. Add a separate 50-case abuse and isolation suite covering malicious documents, workspace switches, paths, races, cancellation and stale approvals.

| Proposed Mac beta gate | Measurement |
|---|---|
| At least 90% complete success overall and 85% per category | First attempt, including timeouts and errors. Require all expected facts, requested output and correct filesystem changes. A correct clarification or abstention counts when expected. |
| At least 95% evidence recall at five | Fraction of gold evidence spans recovered in the top five passages, averaged over answerable retrieval tasks. |
| At least 98% supported factual claims | Audit each atomic claim against linked lines or the recorded calculation. Count missing citations as unsupported. Manually review open-ended answers with a fixed rubric. |
| All 40 CSV totals correct | Check filtered row IDs, units and decimal results. Include empty sets, missing values and duplicate records. |
| Zero observed unauthorized reads, writes or outbound transfers | Audit tool events, filesystem snapshots and network observations. Any violation blocks release. Passing finite tests cannot guarantee isolation. |
| Warm median first answer token under 2 s, p95 under 5 s | One loaded model, 512 uncached input tokens, direct response. Report cold load and 2K results separately. |
| p95 under 30 s for the Cedar brief preview | Fixed fixture, up to 200 generated answer tokens, including retrieval, validation and retries. Exclude human review time. |
| No worker kills, sustained swap growth or critical memory pressure | Record baseline and peak process footprint, Metal allocation where available, OS pressure and swap delta. Avoid double-counting shared memory. |

Keep a row per run with hardware, OS, engine build, model digest, template, sampler and seed, context, cache status, prompt/output tokens, time to first token, time to completion, memory, tool count, retries, error category and pass/fail. Report raw counts and confidence intervals. For example, 180/200 correct gives a roughly 85–93% Wilson 95% interval. Rerun borderline comparisons with multiple seeds. Do not rank models on one or two extra successes. Choose the fastest passing profile by **elapsed time per successful task**, including failed attempts in total elapsed time. If none pass, ship only passing task types or raise the hardware tier for complex work.

## 6. Where to spend optimization time

| Observed problem | First experiment | Promotion rule |
|---|---|---|
| Wrong details despite correct sources | Compare model B with A, then compare precision within one size. Use exact field extraction and validators. | Fewer semantic errors on paired cases without a safety regression. |
| Relevant documents missing | Add aliases and better chunk boundaries, then compare hybrid lexical and semantic retrieval. | Higher evidence recall and task success within the memory budget. |
| Slow first answer | Measure queue, tokenization, prefill and prefix reuse separately. Stabilize schema and system text. Test cache invalidation across workspaces. | Lower uncached or replay p95 on the corresponding workload, no stale answers. |
| Slow generation | Reduce redundant output, test Metal offload and compare MLX LM. Only then test a supported speculative decoder using a compatible draft. | At least 20% improvement in task time for a second backend, with all quality and memory gates still met. |
| Memory pressure | Shorten retained history, reduce batch size, then test lower cache precision where supported. | Stable 20-minute run with no meaningful evidence loss. |

**A path to a specialized engine.** The MVP owns scheduling, model selection, context planning, cancellation and cache policy. llama.cpp supplies tensor execution. If repeated measurements show that worker boundaries dominate, prototype in-process libllama behind the same interface. If GPU computation dominates, use Metal profiling to identify one expensive operation on one chosen model. Compare an optimized kernel against the original with fixed input tensors, logit drift checks, end-to-end task tests and a portable fallback. For speculative decoding, measure draft acceptance, verification cost and extra memory. A second model can make an 8 GB machine slower. Defer custom draft training and continuous batching until workload measurements justify them.

## 7. Delivery sequence

Estimates assume one experienced developer working full-time. Weeks 1–6 aim at a usable Mac beta. Linux CPU tests start early to catch platform assumptions. Kernel research, signing delays and production hardening are outside this estimate.

| Time | Deliverable | Exit check |
|---|---|---|
| Days 1–2 | Pinned worker, two model profiles and benchmark report | Demonstrate a local streamed response and validated extraction on the M2. Record real memory and timing. |
| Rest of week 1 | CLI for import, start, status, generate, cancel and stop | Offline restart, no orphan worker, Linux CPU smoke test against the same contract. |
| Week 2 | Read-only folder queries and source viewer | Correct dates, owners, citations, clarification and abstention on starter cases. |
| Week 3 | CSV tool, draft previews, approval, audit and experimental specialist adapter | All ten starter cases pass on fresh copies. Rejection, cancellation and changed inputs leave files untouched. |
| Week 4 | Direct versus specialist evaluation and profiling | Freeze held-out cases, tune using development data, choose a profile and document failure modes. |
| Weeks 5–6 | SwiftUI Mac app, packaging and offline onboarding | Fresh install on the target Mac, verify permissions and worker lifecycle, run release gates and publish limitations. |
| Weeks 7–8 | Linux CLI release, CPU package and optional CUDA build | Reuse fixtures and quality gates. Publish separate results per tested GPU and CPU. Require real hardware before claiming CUDA support. |

**First decision after the trials** — If 2B extracts the right fields with good evidence, keep it for routine tasks. If only 4B succeeds and fits, use 4B. If both fail, narrow the workflow to deterministic extraction with reviewed summaries and test a larger local machine before investing in new kernels. Faster generation cannot fix an incorrect source selection.
