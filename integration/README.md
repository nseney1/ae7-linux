# AE-7 desktop comparison

This optional command compares the reported profile, ports and direct active stream links of one PipeWire device with the AE-7's ALSA selectors. It needs the same ordinary read access to the card as native status. Installation enables no service and changes no defaults.

The installed manual is available through `man ae7-desktop`. From a terminal in an existing PipeWire session, supply one snapshot with the installed [pw-dump](https://docs.pipewire.org/page_man_pw-dump_1.html) tool.

```sh
set -o pipefail
pw-dump --no-colors | ae7-desktop --compare
```

## Command reference

- `ae7-desktop --version` shows the package version without a snapshot or sound device.
- `ae7-desktop --compare < SNAPSHOT` reads an existing private file from standard input.
- `pw-dump --no-colors | ae7-desktop --compare` compares a fresh snapshot.

Use `ae7-desktop --help` to check the syntax. The adapter reads standard input once per invocation. It never launches a client, contacts a daemon, opens a PCM stream or writes to an ALSA control. Use a pipe to avoid storing the graph, which can contain private client and file names. Only supply snapshots from a trusted source. The command rejects terminal input, waits up to two seconds for the input to finish, and limits it to 2 MiB and 4096 graph objects. Use a fresh dump after a route change or reconnect. Missing or ambiguous devices and inconsistent identities produce an error.

The comparison checks the PCI slot, device identifiers and current ALSA card against independently discovered hardware. A sink or source must also match a native device number and direction. The number after `active-stream-links` counts reported active links directly between the node and application streams. A stereo application may use multiple links. Indirect paths through filters and virtual devices remain uncounted. A zero count says nothing about the presence of audio.

`labels=agree` and `labels=differ` compare known analog port names with the selectors. Unmapped, unavailable or ambiguous paths and automatic output detection give `labels=unknown`. The ACP and UCM values reproduce reported properties. An absent property remains unknown. The two snapshots are sequential. Neither active links nor matching labels establish a physical signal, working jack, loudness or policy ownership.

Exit status 0 means the comparison completed. A label disagreement is a diagnostic finding. Exit status 1 reports an error. Stopping use or removing the optional package leaves the independent native CLI and the current desktop routing policy in place.
