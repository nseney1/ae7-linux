# Checking an AE-7 on Linux

Start with the device, then the desktop route, then the physical jack. The commands below only inspect state. Run them in a terminal in your own desktop session. No root access or checkout is needed. Review results locally because listings can include unrelated devices and application names.

## Read-only checks

### 1. Identify the card

```bash
lspci -nnk -d 1102:0010
grep -H '^Codec:' /proc/asound/card*/codec*
grep 'CA0132' /proc/asound/pcm
journalctl -k -b --no-pager -o cat -g 'ca0132.*DSP'
```

Look for subsystem `1102:0081`, the AE-7 codec, analog playback/capture and digital playback. A boot message saying the DSP is running establishes initialization. A restricted or empty journal leaves its state unknown. If no matching PCI device appears, check card identification before changing mixer settings.

### 2. Compare the desktop and the card

```bash
wpctl status -n
pactl list cards
pactl list sinks
pactl list sources
```

Match the PCI address from `lspci` to the desktop card. Check its **active profile**, the sink and source **active ports**, and whether the application actually uses those nodes. A sink plays sound. A source supplies audio for capture. A monitor of a sink is a separate source from a microphone.

The next example uses the ALSA ID `Creative`. First confirm that its `cardN` matches the AE-7 codec from step 1. For a different ID, read `/proc/asound/cardN/id` for the matching card and substitute that ID in the commands.

```bash
realpath -e /proc/asound/Creative
```

```bash
(
  for control in 'Output Select' 'Input Source' 'Surround Channel Config' \
    'HP/Speaker Auto Detect Playback Switch' 'IEC958 Playback Switch' \
    'AE-5: Headphone Gain' 'Enable OutFX Playback Switch'
  do
    timeout 5s amixer -c Creative cget "name=$control" || exit "$?"
  done
)
```

For an enum, read the `Item` matching the numeric `values` field. For instance, the observed card listed `Speakers` and `Headphone` under `Output Select`. A headphone port marked unavailable, an auto-detect switch and the selected output are three separate observations. Avoid assuming any one of them proves which jack is sounding.

| Symptom | First thing to isolate |
| --- | --- |
| Playback goes to a different device | Compare the application target with the default sink and the AE-7 sink. |
| Speakers work but headphones are silent | Check the dedicated headphone connection, module knob, output selection and port availability. |
| Microphone is silent or the input says Line In | Compare the shared jack, desktop source, `Input Source`, capture mute and boost. |
| Only front speakers play | Verify a discrete six-channel source, desktop profile, card speaker layout and all three analog cables. |
| Optical receiver reports stereo | Identify whether the source is stereo PCM, a compressed stream or a live encoder. |
| A mixer query fails | Record the exact control and error. Distinguish an absent control from missing permissions or a disconnected card. |

## Physical tests to run with an operator

These checks require equipment and may change routing. They remain **untested** until someone confirms the result on the named hardware. Before starting, note the application target, defaults, profile, ports, mutes, levels, gain and effects. Stop playback, lower volume at both ends and keep headphones off your ears when switching. Use the lowest suitable gain. Avoid monitoring a live mic through nearby speakers.

Follow [Creative’s connection diagram](https://files.creative.com/manualdn/Manuals/TSD/14188/7g41NgsIQX/SB%20AE-7%20-%20Quick%20Start%20Guide.pdf#page=1). For the SB1521, connect both leads to the card's headphone and mic/line jacks. The speaker front output is a different jack. Test the 3.5 mm and 6.3 mm sockets separately. Creative gives the 6.3 mm microphone input priority when both are occupied.

| Path | Procedure | Pass condition |
| --- | --- | --- |
| Stereo | Use a quiet left/right identification signal through the front speaker output. | Only the named speaker sounds, with no swapped channels. |
| Headphones | Compare direct connection with each SB1521 headphone socket. Turn the knob slowly from minimum. Switch back to speakers. | Left and right remain distinct, the knob changes level and the inactive output stays quiet. |
| Mic and line | Use a local input meter. Try the built-in mic, each external mic input individually, then a known line source in line mode. | Only the intended source drives the meter, mute works and the signal does not clip. No recording needs to be shared. |
| Analog 5.1 | Connect front, rear and center/subwoofer pairs. Use separate front left, front right, rear left, rear right, center and low-frequency signals. Disable upmixing for the test. | Identify each channel at the correct physical output. Check bass management before blaming a crossover or subwoofer. |
| Optical PCM | Use a compatible receiver at low volume and stereo PCM. | Receiver reports PCM, holds lock and reproduces both channels cleanly. |
| Optical passthrough | Use a known encoded test stream with a player and receiver that explicitly support its format. | Receiver reports the expected codec and maps the channels correctly. |
| Optical live encoding | If available, send separate channel signals through the AC-3 encoder profile to a compatible receiver. | Receiver reports AC-3 and each channel reaches its intended output. |
| Effects and capture | Compare one effect at a time, then turn it back off. Test monitor capture separately with a known local signal. | The intended path changes and returns to baseline. Monitor and mic signals remain distinguishable. |
| Recovery | Repeat after idle, suspend/resume, cold boot and switching away and back. Test with another audio device present. | No dropouts, channel swaps or unexpected gain changes. Unrelated routes and defaults stay intact. |

For digital tests, use equipment that can decode the selected format. Stop on unexpected noise. Never send a compressed bitstream to a PCM-only output. Restore the original setup and verify the before/after values, including other audio devices.

## Software acceptance tests

Use public commands once implemented. Keep hardware tests separate from automated fixture results.

- Test no card, a different subsystem with the same PCI device ID, multiple matches, renumbered devices and missing or malformed identity data. Require a precise diagnostic and zero writes.
- Exercise permission denial, absent controls, type mismatches, invalid enum values, session loss and timeouts. A failed read must stay unknown.
- Simulate external changes and partial failures at the ALSA or session boundary. Check that a preview has no side effects, a verified transition is repeatable, and rollback never overwrites a newer user choice.
- Run native build, test and lint checks on both target distributions. Use a real AE-7 for the table above. Record unsupported, unavailable and untested features separately.

## Reporting a result

Use one row per route and distribution. A profile appearing in a list only establishes discovery. Omit hostnames, usernames, serial numbers, raw logs, application history and recordings.

| OS and kernel | Audio stack versions | Card subsystem and connection | Profile, port and mixer state | Expected and actual result | Restored? |
| --- | --- | --- | --- | --- | --- |
| _Fill in_ | _Fill in_ | _Fill in_ | _Fill in_ | _Pass, fail or untested with reason_ | _Yes, no or unchanged_ |
