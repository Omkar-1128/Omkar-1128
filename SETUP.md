# Setup
1. Back up your current README.
2. Upload everything into `Omkar-1128/Omkar-1128` (default branch), keeping the folders. SETUP.md is optional.
   Browser uploads can skip the hidden `.github` folder: if so, use **Add file > Create new file**, name it
   `.github/workflows/update-stats.yml` and paste the contents.
3. Settings > Actions > General: allow actions, and under **Workflow permissions** select **Read and write**. No secrets needed.
4. Actions tab > **Update profile stats** > **Run workflow**.
5. Check for a new "update profile stats" commit and real numbers on your profile (hard-refresh if cached).

It then runs daily (07:47 IST; GitHub may delay it). If it fails, the previous cards stay.

## Notes
- Numbers cover public, owned, non-fork repositories. Streaks and totals cover the past year, not all time. Dates use UTC.
- If you enabled "Private contributions" on your profile, anonymous counts may be included in totals.
- GitHub can disable schedules in inactive repositories; re-enable it from the Actions tab.

## Troubleshooting
- Cards still say "Waiting": open the failed run's log.
- Push rejected (403): step 3, or a branch protection rule.
- Push rejected (non-fast-forward): you edited during the run; run it again.

## Alternative
`lowlighter/metrics` is another Actions-based generator. It was not evaluated here; read its current docs first.
