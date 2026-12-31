# ae7-linux

An independent project to make the Creative Sound Blaster AE-7 and its SB1521 desktop module easier to use on Ubuntu and Linux Mint.

**Status — design and hardware discovery.** This repository contains a plan and a test guide. There is no driver or application to install here yet.

## Which part needs software?

[Creative identifies the SB1800 as the PCIe card and the SB1521 as the Audio Control Module](https://support.creative.com/kb/ShowArticle.aspx?c=&sid=200208). The module connects to the card through two analog plugs, one for headphones and one for the shared microphone/line input. Its knob adjusts the headphone level within the computer's volume setting. See [Creative’s connection instructions](https://support.creative.com/kb/ShowArticle.aspx?sid=200221) and [jack diagram](https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf#page=1).

Look for the **AE-7** in Linux. There is no separate digital connection from which to read the SB1521 knob position. Other cards can use similar modules, so the software will check the installed card before offering controls.

[Linux already recognizes this AE-7](https://github.com/torvalds/linux/blob/v7.0/sound/hda/codecs/ca0132.c#L1243-L1248). The plan is to keep the distribution driver, build a [Blood](https://github.com/anomalyco/blood) application to manage audio routes and mixer controls, and investigate kernel changes only for reproduced driver faults.

## What works so far?

On one Linux Mint 22.3 system, the kernel initialized the card and its digital signal processor. A temporary native Blood program read three ALSA controls and matched `amixer`. These checks did not play or record audio. Ubuntu still needs an independent hardware run.

| Feature | Evidence so far | Next check |
| --- | --- | --- |
| Speakers and headphones | ALSA offers manual selection and auto detection | Compare the card jack with both module outputs and the knob |
| Microphone and line input | The desktop and ALSA showed different input names | Identify the actual signal on the shared jack |
| Analog 5.1 | Both the desktop profile and the card layout exist | Confirm each speaker and the subwoofer separately |
| Optical S/PDIF | Stereo and AC-3 profiles appear | Verify receiver lock, format and channel placement |
| Gain, filters and effects | The card exposes mixer controls | Verify safe switching, audible behavior and restoration |

## Where to start

- **Using the card today?** Follow the [read-only checks and listening guide](docs/testing.md). Start with the output device selected by your application.
- **Building support?** Read the [implementation plan](docs/design.md) for the Blood interface, control ownership, failure handling and milestones.

The first deliverable is a read-only diagnostic that can explain why the expected sound route differs from the current one. A desktop control panel will use the same logic once switching is reliable.

[MIT license](LICENSE) for the original project materials. This project is unaffiliated with Creative. It ships no kernel code, firmware or vendor software.
