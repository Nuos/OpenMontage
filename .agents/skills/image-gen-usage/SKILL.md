---
name: image-gen-usage
description: Generate Agnes AI still images and Gate 01 keyframes with the OpenMontage agnes_image tool. Use before compiling or submitting Agnes image payloads, especially when the resulting public HTTPS source URL will feed Agnes image-to-video or keyframes generation.
---

# Agnes Image Generation

Use `agnes_image` only inside the active pipeline stage and after the stage director authorizes image generation.

## Preconditions

1. Confirm the approved provider and model remain `agnes-ai` and `agnes-image-2.1-flash` (provider route `agnes-t2i-general-model`). Do not substitute either without approval and a revised decision-log entry.
2. Confirm `AGNES_API_KEY` is available through the runtime environment. Never print it or copy it into prompts, payload manifests, logs, artifacts, source files, or command history.
3. Keep representative-sample and batch locks from the workflow. A Gate 01 sample approval does not authorize a later batch unless the workflow says so.
4. Write every image to an explicit project path under `projects/<project-id>/assets/images/`.

## Compile Before Submission

1. Build the prompt from the approved identity, scene topology, action phase, composition, lighting, camera, fixed variables, and forbidden changes.
2. Compute and record the SHA-256 of the exact prompt.
3. Build the exact request payload, then compute and record its canonical JSON SHA-256 before calling the tool.
4. For the current model, send only the supported image fields: `model`, `prompt`, `n`, and `size`. **Do not send `response_format`.** A live request containing it returned HTTP 400 and produced no media.

Example logical payload:

```json
{
  "model": "agnes-image-2.1-flash",
  "prompt": "<compiled prompt>",
  "n": 1,
  "size": "1280x720"
}
```

Pass the same values plus the explicit `output_path` to `agnes_image.execute(...)`; do not write an ad-hoc API caller.

The tool's historical 1152x768 default is 3:2, not 16:9. For a 16:9 delivery contract, pass an explicit verified size such as 1280x720 and retain the provider's actual returned dimensions in provenance. Never infer aspect ratio from the default.

## Rate and Result Contract

- Agnes submissions are limited to 1 RPM. Run them serially and let the shared client enforce its interval; do not parallelize or bypass the limiter.
- Preserve both the downloaded project file (`output_path`) and the provider's original `source_url` in the result and asset manifest.
- Before routing an image into Agnes I2V/keyframes, require `source_url` to be a public `https://` URL. A local file path or base64-only result is not a valid downstream Agnes reference; surface it as a blocker instead of silently changing provider or mode.
- On HTTP 400, record the rejected payload hash and exact unsupported field, make the smallest contract correction, revalidate offline, then retry the same approved provider/model only when the pipeline still authorizes it.

## Endpoint and account-key matching

- International account/key: use `https://apihub.agnes-ai.com/v1`; mainland-China users of the same international account/key may use the official mirror `https://apihub.agnes-ai.cn/v1` without re-registering or replacing the key.
- Newly registered domestic account/key: use `https://api.agnes-ai.cn/v1`. Domestic and international accounts, keys, and account data are not interoperable; never cross-pair their keys and endpoints.
- After changing the API base, restart the application or service before retrying. Use the documentation for the corresponding site because domestic and international contracts may differ.
- For timeout, HTTP 401, HTTP 403, or `Load failed`, check key origin and endpoint pairing first. Do not treat a field-specific HTTP 400 as an endpoint failure: the 2026-08-01 OpenMontage request failed because `response_format` was unsupported, so the correct response was to remove that field while retaining the approved endpoint/provider/model.

## Gate 01 Review

Present generated anchors and K1/K2/K3 frames visibly before video generation. Check single-frame legality, identity and wardrobe continuity, scene topology, action phase, camera composition, interpolatability, and absence of text/watermarks. Record the Gate 01 decision and stop at `awaiting_human`; do not start sample video or batch generation until the required approval is explicit.
