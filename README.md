# ae7-linux

Native ALSA support for the Creative Sound Blaster AE-7 and its SB1521 desktop module on Ubuntu and Linux Mint.

**Status — design and hardware discovery.** This repository contains a plan and a test guide. There is no driver or application to install here yet.

## Which part needs software?

[Creative identifies the SB1800 as the PCIe card and the SB1521 as the Audio Control Module](https://support.creative.com/kb/ShowArticle.aspx?c=&sid=200208). The module connects to the card through two analog plugs, one for headphones and one for the shared microphone/line input. Its knob adjusts the headphone level within the computer's volume setting. See [Creative’s connection instructions](https://support.creative.com/kb/ShowArticle.aspx?sid=200221) and [jack diagram](https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf#page=1).

Look for the **AE-7** in Linux. There is no separate digital connection from which to read the SB1521 knob position. Other cards can use similar modules, so the software will check the installed card before offering controls.

[Linux already recognizes this AE-7](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L1243-L1248). The planned [Blood](https://github.com/anomalyco/blood) application will use [ALSA hardware controls](https://www.alsa-project.org/alsa-doc/alsa-lib/control_plugins.html) directly. **No PipeWire, PulseAudio or WirePlumber dependency is planned for core features.** A separate optional integration can explain where desktop applications send audio. Keep the stock driver unless a reproducible fault requires an upstream fix.

## What works so far?

On one Linux Mint 22.3 system, the kernel initialized the card and its digital signal processor. A temporary Blood program read three ALSA controls with the desktop audio session inaccessible. Its output matched `amixer`. The process opened only read-only controls on the selected card, made no socket connections and opened no playback or capture stream. Ubuntu still needs an independent hardware run.

| Feature | Evidence so far | Next check |
| --- | --- | --- |
| Speakers and headphones | ALSA offers manual selection and auto detection | Compare the card jack with both module outputs and the knob |
| Microphone and line input | ALSA exposes input selection, with a desktop label mismatch | Identify the actual signal on the shared jack |
| Analog 5.1 | The card offers a 5.1 layout | Confirm each speaker and the subwoofer separately |
| Optical S/PDIF | ALSA lists a digital playback endpoint | Verify receiver lock, format and channel placement |
| Gain, filters and effects | The card exposes mixer controls | Verify safe switching, audible behavior and restoration |

## Where to start

- **Using the card today?** Follow the [read-only checks and listening guide](docs/testing.md). Start with the physical card and mixer selections.
- **Building support?** Read the [implementation plan](docs/design.md) for the Blood interface, control ownership, failure handling and milestones.

The first deliverable is a read-only report of hardware routes, mixer settings and stream availability that works from a text console. A desktop control panel will use the same logic once switching is reliable.

[MIT license](LICENSE) for the original project materials. This project is unaffiliated with Creative. It ships no kernel code, firmware or vendor software.
