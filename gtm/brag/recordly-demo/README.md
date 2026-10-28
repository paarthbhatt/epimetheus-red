> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Recordly Epimetheus demo — BLOCKED

## Result

**BLOCKED — no video was fabricated and no raw recording was produced.**

The Epimetheus platform and marketing site were started successfully:

- Platform: `http://127.0.0.1:8099/` (`/health` returned `{"ok":true}`)
- Marketing site: `http://127.0.0.1:8098/`
- Existing dashboard data was available: 47 campaigns and 932 findings

Recordly was installed and launched under the dedicated X11 display `:99`:

```text
Xvfb :99 -screen 0 1920x1080x24 -ac -nolisten tcp
DISPLAY=:99 npm run dev
```

The Electron window opened, but its mandatory onboarding could not advance to
Permissions or recording. The UI displayed:

```text
Cloud sign-in isn’t available in this build. You can still save videos to your computer.
```

Recordly's authentication documentation and source require a non-anonymous
Supabase session before onboarding can reach recording. This checkout has no
`targets/Recordly/.env.local`, and the required
`VITE_SUPABASE_URL` / `VITE_SUPABASE_PUBLISHABLE_KEY` values were not supplied.
There is no guest or local demo login, so proceeding would require faking an
auth/session state, which was not done.

## Exact attempted path

1. Installed dependencies with `npm ci --ignore-scripts` in `targets/Recordly`.
2. Started the platform and site servers on ports 8099 and 8098.
3. Started `Xvfb :99` and ran `DISPLAY=:99 npm run dev` in `targets/Recordly`.
4. Reached the Recordly onboarding window, but the required auth gate stopped
   the flow before source selection, recording, editor, or export.

The failing step is therefore the Recordly GUI onboarding/recording transition,
not FFmpeg or the Epimetheus dashboard. No MP4, WebM, WAV, or raw capture exists
under this directory, and there are no QC frames because there is no genuine
recording to validate.

## Verification

- `/health`: HTTP 200 with `{"ok":true}`
- `GET http://127.0.0.1:8099/campaigns`: 47 campaigns
- `GET http://127.0.0.1:8099/findings`: 932 findings
- Recordly Electron launched under `DISPLAY=:99` and opened its onboarding UI
- No video output was claimed or generated
- Time spent: approximately 20 minutes

To continue, provide a valid Recordly Supabase project URL and publishable key
in `targets/Recordly/.env.local`, complete a real sign-in in the `:99` session,
then rerun the capture and export flow. Do not use service-role credentials.
