# Visual Analysis Prompt

Analyze each scene and representative frame. Return structured JSON, not prose only.

For every scene, fill all five aspects:
1. **Subject** — identity, count, role, appearance, costume, distinguishing anchors.
2. **Subject Motion** — actions in temporal order, interactions, gesture and expression.
3. **Scene** — overlays separately; setting, time, weather, lighting, props, dynamics.
4. **Spatial Framing** — shot size, frame position, foreground/midground/background,
   camera height relative to subject, and changes over time.
5. **Camera** — playback speed, lens character, angle, focus/DoF, steadiness and movement.

Rules:
- Use `N/A` instead of silently omitting an aspect.
- Separate `observed_facts` from `interpretations`.
- Attach `evidence_refs` with `scene_id`, `frame_id`, `timestamp`.
- Give each identity and inference a confidence value.
- When frames conflict, request extra sampling before deciding.
- Do not infer age, relationship, occupation or intent solely from appearance.
