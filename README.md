# Orca remote server SDK

Run the [Orca](https://github.com/stablyai/orca) server-only Linux build inside
a workshop and connect to it from Orca on the same host. The workshop appears
as a separate remote Orca server, reached through a local Workshop tunnel.
This does not automatically create a workshop for each Orca workspace.

The SDK targets Ubuntu 24.04 and 26.04 on amd64 and arm64. It pins Orca
1.4.304 and checks each release archive against the hash in `sdkcraft.yaml`.
The server-only build does not include Orca's browser panes, dictation, or web
client. Install and authenticate coding agents separately in the workshop.

## Build and launch

From this SDK directory, run `sdkcraft try --platform ubuntu@24.04:amd64`.
Use the base and architecture of your workshop, such as `ubuntu@26.04:arm64`.
Set the same base in your project's workshop definition and add the SDK and a
host-side tunnel plug as shown below.

```yaml
name: dev
base: ubuntu@24.04
sdks:
  - name: system
    plugs:
      orca-remote:
        interface: tunnel
        endpoint: 127.0.0.1:16768
  - name: try-orca-remote
  - name: codex
    channel: latest/stable
```

Launch a new workshop with `workshop launch dev`, or apply the definition to
an existing one with `workshop refresh dev`. Orca listens on the workshop's
`127.0.0.1:6768`; Workshop forwards the host's `127.0.0.1:16768` to it.
The host port must be free.

The [Codex SDK](https://github.com/canonical/codex-sdk) in this example
provides the agent separately from Orca. Authenticate it inside the workshop,
for example with `workshop shell dev` followed by `codex login --device-auth`.
The Codex SDK persists its own configuration and credentials across workshop
updates. Other agent SDKs can be used instead.

## Connect

On the host running Workshop and Orca, obtain the access link as the workshop
user:

```sh
workshop exec dev -- sh -c 'sed -n "s/^Pairing URL: //p" "$XDG_RUNTIME_DIR/orca-remote-startup.log"'
```

Paste it into **Settings → Remote Orca Servers → Add Server** on the client.
The link is a credential: do not publish it or put it in a ticket or log. The
SDK keeps the startup output in a user-private runtime file, not the journal,
and removes it when the service stops. The startup offer is consumed when a
client pairs. To pair another client, restart the service and read the new
offer:

```sh
workshop exec dev -- systemctl --user restart orca-remote.service
```

Restarting interrupts the server connection. Orca's `pair` command currently
tries to widen the listener and fails when the server is pinned to loopback;
the startup offer avoids exposing the workshop listener to its network. The
Workshop tunnel is bound to host loopback; no SSH tunnel is needed.

For Git projects, prefer a separate clone inside the persisted workspace
mount, such as `/home/workshop/orca/workspaces/projects/my-repo`, and add that
path in Orca. If Orca creates worktrees from a repository mounted at
`/project`, Git records workshop-only absolute paths in that repository. Git
on the host can then report those worktrees as prunable; host-side worktree
pruning or maintenance could remove their metadata. Avoid host-side pruning of
such repositories, or use a separate workshop-owned clone instead.

The access link advertises `127.0.0.1:16768`. If that port is already in use
on the host, choose a free port, change the system plug to match, and set the
address advertised by Orca inside the workshop before restarting the service:

```sh
workshop exec dev -- sh -c 'printf "%s\n" "ORCA_PAIRING_ADDRESS=127.0.0.1:NEW_PORT" > "$HOME/.config/orca/workshop.env"'
workshop exec dev -- systemctl --user restart orca-remote.service
```

Replace `NEW_PORT` with the numeric port in the system plug. Refresh the
workshop after changing the plug. `workshop.env` is a systemd environment file
and is persisted with the Orca profile.

## State and diagnostics

The `orca-config` mount persists `/home/workshop/.config/orca`, including
pairing grants and managed Orca data; `orca-workspaces` persists Orca's default
`/home/workshop/orca/workspaces` worktree directory. The project itself is
mounted at `/project`. Custom worktree paths, agent credentials and agent
session data outside these mounts need their own persistent storage. Protect
backups of the profile: they contain credentials and pairing identity. Do not
clone that identity into another workshop.

```sh
workshop info dev
workshop exec dev -- orca-ide status --json
workshop exec dev -- systemctl --user status orca-remote.service
workshop exec dev -- journalctl --user -u orca-remote.service
```

The SDK health check verifies the service and its local TCP listener; use
`orca-ide status` to check runtime readiness. Workshop refresh recreates the
container, so running processes do not survive it. Upgrading the server
requires a new SDK build and workshop refresh; the headless server cannot
self-update.
With Orca 1.4.259, the journal can report `EROFS` when Orca tries to remove
`.orcad-stop-request` from the read-only SDK directory. The server starts and
the systemd service can be restarted despite this warning; other uses of that
stop-request mechanism have not been validated.

## Tests

`sdkcraft test` runs the Spread integration suite on an LXD VM. It requires a
working LXD installation and Workshop's normal test prerequisites. The suite
launches a workshop, checks the service and tunnel, pairs a CLI client, and
checks a worktree across a refresh.
