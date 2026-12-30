[← Back to the player guide](../README.md) · [Scene list](SCENES.md) · [Printable controls](Hamlet-NES-Live.pdf)

# Install Hamlet NES Live on an R36S

Original NES production by **[@hoodbroskillson](https://github.com/hoodbroskillson)** · [Hamlet on the NES](https://github.com/hoodbroskillson/hamlet-nes)

**Already see Ports → Hamlet NES Live?** Open it. The first minute of *Super Mario Bros.* is part of the show. [Skip to the controls](../README.md#controls-at-a-glance).

This guide covers a **64-bit ArkOS** handheld with an **EASYROMS** partition and a `ports` folder. The live player takes about **134 MiB** in addition to your game file. It runs offline once installed.

## Which files do you have?

| What you have | Where to start |
| --- | --- |
| A working card or a backup with `Hamlet NES Live.sh` and `hamlet-live` | [Copy the two items](#copy-the-two-items) |
| A private build folder named `port` containing `hamlet.so`, `inputs.bin` and `launcher` | [Prepare the two items](#prepare-the-two-items) |
| The source code from GitHub | [Build your own package on a Mac](../live/BUILD.md) first. The download has the code and guides. You supply the game and build the performance locally. |

## Check the game file

You need your own unzipped **Super Mario Bros. (World)** NES cartridge dump. The tested file is 40,976 bytes. The player checks its contents at launch, so changing a filename cannot fix a different version. You do **not** need a separate Hamlet ROM.

Open the small text file `cartridge.path` in your package. It tells you where the player expects your game. For example, if the line reads `/roms/nes/My Game.nes`, the file on the card belongs at `EASYROMS/nes/My Game.nes`. Keep the spelling, spaces and subfolders the same. The player reads the game without changing it.

## Prepare the two items

If you already have a backup of a working card, skip this section. If you just built the player, start with the **generated** `build/live/port` folder.

1. Make a copy of the `port` folder on your computer and name that copy **`hamlet-live`**.
2. Leave `install_live.sh` out of the copy. That script is for the [Terminal installation method](../live/BUILD.md#install).
3. **Copy** the file called `launcher` from inside `hamlet-live` to the folder beside it. Leave the original `launcher` inside the folder.
4. Rename the outside copy **`Hamlet NES Live.sh`**. Make sure it ends in `.sh` with no extra `.txt`.

You now have one launcher and one folder. Keep them together.

## Copy the two items

1. Shut down the R36S fully. Put the game card in your computer and open **EASYROMS → ports**. Leave any other partitions alone.
2. If you’re moving from a working card, copy **`Hamlet NES Live.sh`** and the entire **`hamlet-live`** folder from its `ports` directory. This also brings over your bookmark if you have one.
3. Place the two items **side by side** in the new card’s `ports` folder. If you see an existing live installation, back it up before replacing anything. The older `Hamlet NES.sh` and `hamlet-nes` can stay where they are.
4. Check the layout below. Eject the card, put it back in the R36S and turn the handheld on.

```text
EASYROMS
├── nes
│   └── …your game at the location in cartridge.path
└── ports
    ├── Hamlet NES Live.sh
    └── hamlet-live
        ├── cartridge.path
        ├── hamlet.so
        ├── inputs.bin
        ├── launcher
        ├── live.json
        ├── player.py
        ├── states.bin
        └── …the other files in the same folder
```

## Check the first minute

Choose **Ports → Hamlet NES Live**. Mario moves automatically. After about **59 seconds** the Hamlet title appears. If you want to check the voices quickly, press **R1** once during Mario’s opening and wait about eight seconds for Barnardo to ask “Who’s there?”

<p align="center">
  <img src="screenshots/hamlet-title.png" width="380" alt="The title card after the Mario opening.">
  <img src="screenshots/midnight-watch.png" width="380" alt="Barnardo and Francisco on the castle wall with the first line, Who’s there?">
</p>

Press **Start**, then **B** to save and quit. Reopen **Hamlet NES Live** and choose **Start** to resume. [See the pause and resume screens](../README.md#save-your-place).

## Troubleshooting

| What you see | What to try |
| --- | --- |
| Only **Hamlet NES** is listed | That’s the older player. Check that `Hamlet NES Live.sh` is directly inside `ports` and that the name ends in `.sh`. Restart EmulationStation after copying. |
| Launch takes you back to the menu | Check that `hamlet-live` sits beside the launcher and contains `player.py` directly. Check the game location in `cartridge.path`. |
| Mario moves without your input | That’s the scripted opening. Wait for the title or press **R1** once. |
| The title is quiet | Wait for “Who’s there?” and check the normal volume and headphone connection. Speech uses the same output as game audio. |
| You hear the start of a scene instead of the famous line | In **X → Scenes & Lines**, select the entry in quotation marks. |
| No resume option appears | A new show and a finished show both start at the beginning. Pause and press **B** to save. Open the same edition again. |

If you have Terminal access, read `/tmp/hamlet-live.log` after a failed launch and before trying again. From `/roms/ports/hamlet-live`, `sha256sum -c SHA256SUMS` checks the installed files. [More diagnostics](../live/BUILD.md#check-the-build).

Keep the game, controller movie, state files and your private build off GitHub. The normal RetroArch cores and saves stay in place.
