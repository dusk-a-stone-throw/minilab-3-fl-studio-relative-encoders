**English** · [Русский](README.ru.md)

# Arturia MiniLab 3 relative encoders for FL Studio

An FL Studio MIDI script for the **Arturia MiniLab 3**. It lets you assign all eight endless encoders with **Link to controller** and fixes the jump toward the center that can happen when FL Studio treats relative MIDI CC messages as absolute positions. After you move a parameter with the mouse, the next encoder step starts from its new value. Installation consists of configuring a user preset and copying a folder into FL Studio.

## Download

| Package | When to use it | Startup log |
| --- | --- | --- |
| [Python-only ZIP](install/MiniLab-3-Relative-Encoders.zip) | Start here. Two `.py` files provide all eight encoder mappings and debug logging. | `mouse_guard='burst-only: …'` and `burst_guard_ms=180` |
| [Windows x64 debug ZIP with `.pyd`](install/MiniLab-3-Relative-Encoders-Debug-Win64.zip) | Use this if a parameter still jumps after you turn an encoder while dragging the on-screen knob, as observed in Vital. It reads the primary mouse button directly. | `mouse_guard='win32'` and `burst_guard_ms=0` |

The tested setup was **Windows 11 with FL Studio 26.1.4 build 5589, MIDI Scripting API 45**. Hardware tests covered Fruity Balance Volume and Vital Oscillator 1 Pan. Both packages worked in the reported setup. All eight CCs were checked through MIDI captures and automated tests with a simulated FL Studio API. Other FL Studio builds, automation recording, and global links still need separate testing. The Windows ZIP includes modules for 64-bit CPython 3.12–3.15. FL Studio supplies its own Python interpreter.

## Installation

### 1. Set up a MiniLab 3 user preset

1. Connect the MiniLab 3 over USB. Open **Arturia MIDI Control Center** and select **MiniLab 3**.
2. Create a local template or copy an existing user template. You can name it `Relative`. Back up the preset before overwriting an occupied slot.
3. Set the eight small encoders **K1–K8** to send **CC** messages on MIDI channel **1** using a relative encoding. The script accepts `65` as increase and `63` as decrease. Start with **Relative #1** in MIDI Control Center and check the actual values with the raw MIDI logger below if the link jumps or fails to respond.

   | Encoder | K1 | K2 | K3 | K4 | K5 | K6 | K7 | K8 |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | MIDI CC | 102 | 103 | 104 | 105 | 106 | 107 | 108 | 109 |

4. Use **Store To** or drag the template to an available **User** slot. Enable the slot in **Device Settings** if needed. On the MiniLab 3, hold **Shift** and press **Pad 3** to cycle to your user preset. Close MIDI Control Center before opening FL Studio.

[Arturia MiniLab 3 downloads and manual](https://www.arturia.com/products/hybrid-synths/minilab-3/resources) · [MIDI Control Center user templates](https://support.arturia.com/hc/en-us/articles/6104313005340-MIDI-Control-Center-MCC-General-Questions)

### 2. Copy the script into FL Studio

1. In FL Studio, open **Options → File settings** and locate **User data folder**. The Windows default is `Documents\Image-Line\FL Studio`. Use the path shown in your installation.
2. On the GitHub page for your chosen ZIP, click **Download raw file**. Extract it and copy the entire `MiniLab 3 Relative Encoders` folder into `Settings\Hardware` inside the **User data folder**. The resulting layout should look like this.

   ```text
   <User data folder>\Settings\Hardware\MiniLab 3 Relative Encoders\
       device_MiniLab3Relative.py
       MiniLab3RelativeSettings.py
   ```

3. With the Windows package, the `_minilab3_mouse.*.pyd` files sit next to the two `.py` files. When switching packages, move the old folder outside `Settings\Hardware` first so FL Studio picks up only the chosen package. If you customized sensitivity or acceleration, carry those settings over. Restart FL Studio after copying.

[Where FL Studio loads MIDI scripts](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm#script_files)

### 3. Select the MIDI controller type

1. Open **Options → MIDI settings** (`F10`). Under **Input**, select the main `Minilab3 MIDI` input and click **Enable** if it is disabled.
2. Select **MiniLab 3 Relative Encoders (user)** under **Controller type**.
3. Keep the existing port number if you want to reuse project links. If the input has no assigned port, choose an unused number from `0` to `255`. The tested setup used `236`. The script reads whichever port you assign. An enabled input is sufficient for the encoder mappings.
4. Open **View → Script output**. `ML3REL init` shows the input name, port, and mouse guard mode. Check for `missing_api=[]`.

### 4. Link encoders to FL Studio or VST parameters

1. For a first test, add **Fruity Balance** to a free Mixer slot. Right-click **Volume** and select **Link to controller**.
2. In **Remote control settings**, leave **Mapping formula** set to **Default** and enable **Auto Detect**. Turn K1. FL Studio should detect the input port, channel 1, and CC 102. If necessary, enter **Port**, **Chan**, and **Ctrl** manually.
3. Turn K1 both ways. Set Volume to about 25% with the mouse and turn the encoder one step. Repeat at 75%. Each step should move a little from the position you set.
4. Link K2–K8 the same way. For a VST such as **Vital**, move the desired control with the mouse and choose **Tools → Last tweaked → Link to controller**. If the host does not pick up the change, choose **Browse parameters** from the Plugin Wrapper menu, locate the parameter in the FL Studio Browser, and create the link there.

[Linking MIDI controllers to FL Studio and VST parameters](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/automation_linking.htm)

## Why the encoder jumps and how the script fixes it

Absolute MIDI CC messages represent positions from 0 to 127. In this MiniLab 3 preset, `65` means a relative step of `+1` and `63` means `−1`. Interpreting those bytes as positions makes the parameter jump to around the middle, even if you just dragged it near an endpoint.

The script finds the current link with `device.findEventID`, reads its value with `device.getLinkedValue`, computes the step with `channels.incEventValue`, and applies the result with `general.processRECEvent`. `REC_UpdateControl` refreshes the on-screen knob. Outward steps at the endpoints are skipped. Unlinked messages pass through for **Auto Detect**. Use project links with the **Default** mapping formula. [FL Studio MIDI Scripting API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm)

### Jump after holding the mouse and turning the encoder together

In one Vital test, Pan stayed at `−100%` on screen during a mouse drag while the value returned by the FL Studio MIDI API continued increasing. After release, the knob jumped to the accumulated value.

- **Python-only package.** If the host overwrites a step in the opposite direction during a turn, the script skips the rest of that burst until there is a gap of at least 180 ms. If the host does not report an overwrite, the jump can still occur.
- **Windows package with `.pyd`.** The module queries the primary mouse button. While it is down, the script discards steps from linked encoders. The first step after release applies immediately from the current value. The module runs inside FL Studio. [Windows GetAsyncKeyState](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getasynckeystate)

## Sensitivity, logging, and troubleshooting

Edit `MiniLab3RelativeSettings.py` to change sensitivity (`STEP_RESOLUTION`, default `1 / 127`). Set `FAST_STEP_MULTIPLIER` to an integer such as `2` or `3` for acceleration. The default `1` turns acceleration off. `FAST_INTERVAL_MS` sets the interval for consecutive steps on the same encoder, default `25` ms. `LOG_EVENTS = True` logs CC numbers, parameter names, and values before and after each step in **Script output**. Restart FL Studio after changes.

| Symptom | What to check |
| --- | --- |
| The script is missing from **Controller type** | Check **User data folder** and folder nesting. `device_MiniLab3Relative.py` must be directly inside the script folder. Restart FL Studio. |
| The parameter jumps to the center or does not respond | Check the MiniLab 3 user preset, MIDI channel 1, CC 102–109, port, and **Default** mapping. `ML3REL no link` means the script could not find a matching link for that CC. |
| You want to verify the MIDI bytes | Install the separate [Raw MIDI Diagnostic ZIP](install/MiniLab-3-Raw-MIDI-Diagnostic.zip). Select **MiniLab 3 Raw MIDI Diagnostic (user)** and look for `ch=1`, the expected `cc`, and `value=63` or `value=65` in **Script output**. Restore your controller type when done. |
| The parameter jumps after releasing the mouse | Try the Windows x64 build. Look for `mouse_guard='win32'` at startup and `skipped=mouse-held` while turning with the button down. If you see `burst-only`, keep the full startup line for troubleshooting. |
| Turning a knob triggers a transport command | Check the controller type and selected user preset. CC 102–109 overlap with transport commands in Arturia's stock DAW integration. |

To roll back, close FL Studio, move the `MiniLab 3 Relative Encoders` folder outside `Settings\Hardware`, and restore the previous controller type and MiniLab 3 preset. For Arturia's stock DAW controls, choose **DAW** on the controller and select Arturia's script in FL Studio.

For the factory DAW controls, download Arturia’s original **MiniLab 3 FL Studio DAW Integration Script 1.0.1** from the manufacturer. The Relative Encoders packages above are standalone. [Download the official Arturia ZIP](https://www.arturia.com/api/download/products/minilab-3/daw-integration-script/MiniLab_3_FL_Studio_Daw_Integration_Script_1_0_1.zip) · [Arturia MiniLab 3 resources](https://www.arturia.com/products/hybrid-synths/minilab-3/resources)

See [RESEARCH.md](RESEARCH.md) for measurements and known limitations. The MIDI script lives in `relative/` and the Windows module source is in `native/mouse_guard.c`.
