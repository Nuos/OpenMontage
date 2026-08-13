---
name: agnes-ai-stable-i2v
description: Generate Agnes AI Video V2.0 text-to-video, image-to-video, and keyframe clips through OpenMontage. Use before compiling or submitting Agnes video requests and when diagnosing Agnes endpoint, account-key pairing, polling, frame, or result-contract failures.
---

# Agnes AI Video V2.0

Read this skill immediately before using `agnes_video`.

## Mandatory documentation gate

At Phase 00, open and compare the current official pages:

- `https://wiki.agnes-ai.com/llms.txt`
- `https://www.agnes-ai.com/zh-Hans/docs/overview`
- `https://wiki.agnes-ai.com/zh-Hans/docs/agnes-video-v20`

Record `model_name`, create and result endpoints, T2V/I2V/keyframe fields, frame rules, resolution presets, statuses, result URL, errors, price/quota, verification time, and source URLs. Compare them with the last runtime snapshot. If a critical field changed, record `AGNES_DOCS_CHANGED`, update the runtime adapter for this run, and reject stale payloads. If documentation is unavailable, mark `DOCS_UNVERIFIED`; do not submit a batch or high-cost production using an unverified contract.

## Verified contract (2026-08-01)

- Model: `agnes-video-v2.0`
- Create: `POST https://apihub.agnes-ai.com/v1/videos`
- Preferred result query: `GET https://apihub.agnes-ai.com/agnesapi?video_id=<VIDEO_ID>`
- Legacy result query: `GET https://apihub.agnes-ai.com/v1/videos/<TASK_ID>`
- Statuses: `queued`, `in_progress`, `completed`, `failed`
- Result URL: `metadata.url`
- `frame_rate`: 1-60
- `num_frames`: at most 441 and exactly `8n+1`
- Actual size and duration come from response `size`, `seconds`, and `metadata.size_mapping`

## Official domestic/international endpoint routing notice (2026-08-01)

Choose the API base by the account and API-key system that issued the key. Accounts, API keys, and account data are not shared between the international and domestic systems.

| Account / key origin | Website and platform | Valid API base |
|---|---|---|
| Existing international account and its original key | `https://agnes-ai.com`, `https://platform.agnes-ai.com` | `https://apihub.agnes-ai.com/v1`; users in mainland China may instead use the official mirror `https://apihub.agnes-ai.cn/v1` without re-registering or changing the original key |
| Newly registered domestic account and its domestic key | `https://agnes-ai.cn`, `https://platform.agnes-ai.cn` | `https://api.agnes-ai.cn/v1` only |

Never mix a domestic-site key with an international endpoint, or an international-site key with the domestic account endpoint. When changing the API base, restart the application or service before retrying. The two sites' API documentation may differ; verify the documentation for the selected account system.

For connection timeout, HTTP 401, HTTP 403, or `Load failed`, first verify that the API key origin matches the configured base. An application-level HTTP 400 with a field-specific validation message is not evidence of an endpoint/key mismatch: correct the unsupported field under the same approved provider, model, and endpoint unless separate evidence shows an endpoint problem. In the 2026-08-01 OpenMontage image request, HTTP 400 identified unsupported `response_format`; therefore the endpoint/key route was retained and no endpoint switch was authorized.

### T2V

Use `model`, `prompt`, `width`, `height`, `num_frames`, and `frame_rate`. Optional fields include `negative_prompt`, `seed`, and `num_inference_steps`.

### I2V

Use one public HTTPS image URL in the top-level `image` field. Do not emit the legacy `extra_body.mode: ti2vid` payload unless a newly verified gateway explicitly requires a compatibility adapter.

The prompt states what moves, what remains fixed, body part/direction/range/speed, one main camera move, and the stable final state.

### Keyframes

Use two or three public HTTPS URLs in `extra_body.image` with `extra_body.mode: keyframes`. Keyframes must belong to the same continuous shot, identity, location, and action. They must pass Gate 01 before submission.

## Execution safety

1. Keep `AGNES_API_KEY` only in an environment variable or ignored secret store.
2. Save prompt and payload hashes before submission.
3. Save both `task_id` and `video_id`; poll with `video_id` first.
4. If submission times out but an ID exists, poll it. Do not blindly create a duplicate paid job.
5. Back off for 429/500/503 and preserve the response. Authentication failures are not retryable.
6. Announce tool, provider, model, generation mode, and sample/batch status before a consequential call.
7. Download only into `projects/<project-id>/assets/video/`, then verify container, codec, duration, size, and hash.
8. Run Gate 02 and Gate 03; a successful API status is not an acceptance result.


## Long-term visual-semantic guardrail (2026-08-01)

When a shot contains fire, strong rim light, wet surfaces, or other high-reflection conditions, do not default to leather jackets, PVC, lacquered surfaces, glossy synthetic cloth, or mirror-like costume materials. These materials can cause video models to reinterpret highlights as scars, scratches, claw marks, wounds, or other semantic drift.

Preferred repair: preserve the role, silhouette, and story function by substituting matte cotton, wool, old canvas, coarse woven fabric, or weathered non-reflective field-jacket materials. Use material substitution before relying on negative prompts alone.

## Prompt order

Task function -> reference role -> subject -> scene -> start state -> main action -> end state -> environment -> camera -> fixed variables -> allowed changes -> forbidden changes -> adjacent-shot interface -> measurable acceptance criteria.
