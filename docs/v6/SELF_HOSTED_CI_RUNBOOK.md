# Mission 20 — Self-hosted CI

Use disposable **repository-scoped** runner VMs for the private `muhammadfahrulazwar/azworxquant` repository. Operate these runners only while an owner-approved workflow is queued. Cloud verification of the implementation is separate from GitHub runner registration.

| Runner | GitHub labels | Provisioning |
|---|---|---|
| Windows x64 | `self-hosted`, `Windows`, `X64`, `aq-windows-x64` | Windows 11 or compatible Windows Server x64, Git for Windows, PowerShell, current GitHub runner |
| Ubuntu Linux x64 | `self-hosted`, `Linux`, `X64`, `aq-ubuntu-x64` | Ubuntu 24.04 LTS x64, Git, Bash, curl, current GitHub runner and pre-provisioned Chromium system libraries |

## Trust and isolation

- Both workflows use `workflow_dispatch` only. Each job requires the exact repository, `refs/heads/feature/v6-integration-mvp`, and repository-owner identities for the actor and triggering actor. The full workflow checks out the dispatch commit with a read-only token and disables persisted credentials, submodules and LFS. The smoke workflow has no checkout or repository permissions.
- A job condition governs that workflow. A repository-scoped runner can also receive jobs from other workflow files in the repository. Review the checked-out SHA and all workflow changes with runner labels before connecting. Keep runner access restricted to repositories and writers you trust. Disconnect if that trust assumption no longer holds. Never route pull-request code from an untrusted source to these labels.
- Give each runner its own disposable VM, dedicated unprivileged account and runner root. Use `C:\aq-runner\_work` or `/opt/aq-runner/_work` and a dedicated writable tool cache on the same disposable disk. Configure the runner's `RUNNER_TOOL_CACHE` and `AGENT_TOOLSDIRECTORY` for that cache, and export them in the environment that launches the runner. The account needs no admin or sudo rights at job time. Avoid mounting home folders, host drives, project shares, the Docker socket, cloud credentials, SSH keys, API keys, broker configuration or private HistData. Use an empty runner account profile. Allow loopback for Terminal tests and restrict egress to approved GitHub Actions, package, browser, provenance and advisory endpoints. Deny access to private network resources and metadata services. If provisioning uses a proxy, supply it without embedded credentials, retain loopback exclusions, and configure the approved CA bundle without disabling certificate checks.
- Cap each VM at **4 vCPU, 8 GiB RAM and 40 GiB disk**. The shared workflow concurrency group allows one active smoke or full dispatch. A full dispatch schedules at most two jobs, one per OS. Each job runs its lanes sequentially, with common numerical thread pools capped at two. GitHub job limits are three minutes for smoke, 45 minutes for Windows and 90 minutes for Linux. The driver caps each child command at ten minutes. Set a 15-minute operator cutoff for jobs that stay queued waiting for registration, since job execution timeouts do not bound queue time.

## Register and run

1. In repository **Settings → Actions → Runners → New self-hosted runner**, select the correct OS and x64. Use the current official package and verify the SHA-256 shown by GitHub before extraction. Install machine prerequisites during VM provisioning. On Ubuntu provision Playwright Chromium libraries before connecting, using `python -m playwright install-deps chromium` from a temporary environment with the repo-pinned Playwright version, or the equivalent OS packages. The workflow installs the browser binary without sudo. Windows needs an interactive-compatible headless browser environment and a writable short path for temporary files. Ensure CPython 3.12 and 3.13 can be provisioned through the pinned `setup-python` action and that both support `python -m venv`.
2. Configure as the dedicated account from the runner root. Obtain the short-lived registration token locally from GitHub. Enter it as an ephemeral environment variable; clear it immediately after configuration. Avoid transcripts and shell history containing the token.

   Linux

   ```bash
   cd /opt/aq-runner
   read -rs AQ_RUNNER_REGISTRATION_TOKEN
   ./config.sh --url https://github.com/muhammadfahrulazwar/azworxquant \
     --token "$AQ_RUNNER_REGISTRATION_TOKEN" --labels aq-ubuntu-x64 \
     --work _work --ephemeral --unattended
   unset AQ_RUNNER_REGISTRATION_TOKEN
   ./run.sh
   ```

   Windows PowerShell 7

   ```powershell
   Set-Location C:\aq-runner
   $token = Read-Host 'GitHub registration token' -MaskInput
   try {
     .\config.cmd --url https://github.com/muhammadfahrulazwar/azworxquant `
       --token $token --labels aq-windows-x64 --work _work --ephemeral --unattended
     if ($LASTEXITCODE -ne 0) { throw 'Runner configuration failed' }
   } finally { Remove-Variable token }
   .\run.cmd
   ```

3. Verify the labels and online status in the repository. Dispatch **Self-hosted runner connectivity** on the authorized feature branch. Successful smoke logs show the runner invoked Git. A smoke run consumes the ephemeral registration. Register fresh clean instances for **Self-hosted AzworxQuant verification**. Confirm the run SHA matches the reviewed commit.
4. GitHub requires a workflow file to be present on the repository's default branch for manual dispatch discovery. If the new files exist only on the feature branch, discovery may return 404 or omit **Run workflow**. The maintainer can make the workflow definitions available through their normal reviewed default-branch process, then dispatch against the feature branch. Mission 20 does not change the default branch, merge code or replace required checks.

After the definitions are discoverable, run these commands with the owner account.

```sh
gh workflow run self-hosted-smoke.yml --ref feature/v6-integration-mvp
gh workflow run self-hosted-ci.yml --ref feature/v6-integration-mvp
```

## Verification coverage

Windows and Linux run core, binary-candidate and intelligence regressions on CPython 3.12 and 3.13, plus the mandatory Playwright suite on 3.13. This exercises the desktop/mobile Terminal paths in Missions 18–20 using the verified Lightweight Charts bundle and license. Ubuntu also runs the existing dependency-security script for pinned candidate wheels, licenses, publisher attestations and OSV. The engine lane uses isolated NautilusTrader and existing prebuilt RC10 fixture-reference wheels to run the upstream example, paper-only smoke, replay repeatability, recovery and fixture parity. The RC10 native rebuild and historical admission workflows are separate and untouched. The verification workflow does not upload workspace artifacts. Reviewed outputs are available in job logs.

## Cleanup and troubleshooting

- Let the ephemeral runner finish one job and confirm GitHub removed its registration. Save only reviewed test evidence outside the disposable VM. Destroy the VM or revert to a pre-registration image before another job. For cancellation or a stale registration, stop the runner process, remove the runner from repository settings using GitHub's instructions, and discard the VM. Treat `.credentials`, `.runner`, `_diag`, `_work`, venvs, tool caches and browser profiles as disposable. The lane driver also cleans its private temp directories on normal exit. A hard kill can require VM teardown to clean up child processes.
- **Queued** generally means no matching online runner or the shared concurrency slot is occupied. Check x64 and exact labels, whether the ephemeral registration was already consumed, and the chosen branch. A job skipped at dispatch indicates a repository, branch or owner mismatch. Cancel queued jobs before leaving runners unattended.
- **Setup failure** requires checking the tool-cache permissions, runner version, certificate trust, clock and network access. For browser launch failures check Ubuntu libraries, Windows execution controls and free temporary disk space. For a digest, publisher, license or advisory failure retain the diagnostic and review the pinned artifact. Do not bypass checks or use additional credentials to get a passing run.
- **Runner evidence** requires actual GitHub execution on the local Windows and Ubuntu instances. Workflow lint or a direct Cloud invocation of the test driver verifies configuration or commands only.

[GitHub runner installation](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/add-runners) · [Runner hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions#hardening-for-self-hosted-runners)
