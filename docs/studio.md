# Open Voice ID DNA

The studio runs on one computer. Start with the example workspace to see how a correction changes a new draft without importing your own writing.

## On a Mac

Open **Voice ID DNA.app** if you have a local build. If you have the source folder, double-click **Open Voice ID DNA.command**. It builds and checks the app, then opens it. The first build needs macOS 13 or later, Apple’s Command Line Tools with Swift, and Python 3.10 or later. Python is also needed every time the app runs. The local build is signed for development on the build machine. It has no Developer ID or Apple notarization.

The source launcher keeps the app in `~/Library/Application Support/Voice ID DNA/`. You can open that app directly next time. To install a source update, quit the studio and run the command again. Closing the window stops the local server and ends team sessions.

## On another computer

With Python 3.10 or later, run this inside the project folder.

```sh
python3 -B -m voiceid.server
```

Open the one-time link printed in the terminal in a browser on that computer. Keep the full link private. Leave the terminal running while you use the studio. Press Control-C in the terminal to stop it.

## Try a correction

1. Choose the example workspace and the customer message audience.
2. Open Weekly review. Read the evidence for removing “We’re excited to announce” and approve that change.
3. Open Draft preview and enter “We're excited to announce the wheel is fixed.” Choose **Apply approved edits**. Compare the original with “The wheel is fixed.”
4. Switch audiences to see that the approval applies only to the customer audience. Return to that audience and undo the change in Weekly review if desired.

For your own work, use the separate writing workspace. Import writing you have permission to use. Save repeated before-and-after examples under Corrections. The studio checks for proposals on Monday from 9 a.m. local time while it runs, or when you reopen the workspace after that time. A person must approve each change before it affects previews. Blind comparison records your choices, revisions and publication intent. It does not publish anything.

## Keep writing private

Files are stored locally and are not encrypted by the studio.

| System | Default data folder |
| --- | --- |
| macOS | `~/Library/Application Support/Voice ID DNA/Studio/` |
| Other systems | `~/.voice-id-dna/studio/` |

The example and writing workspaces use separate subfolders. Save exports outside shared or synced folders. Removing the app leaves the data in place. Erasing a workspace does not delete previous exports or independent backups.

Use Team access only with someone you trust to see both workspaces. Give them the plain local address and a private, single-use code. On Mac, **File > Copy Local Studio Address** copies the address without the owner’s sign-in code. The recipient uses a separate browser profile on the same computer while the studio is open. A code expires after 15 minutes. Sessions expire after eight hours or when the server closes. Role permissions apply inside the studio. Anyone with access to your unlocked computer or local files may have broader access.

## Check a Mac build without opening a window

From the project folder, run `macos/build.sh` to compile, locally sign and check the application without opening it. To check an existing build at the default location, run the following command.

```sh
"$HOME/Library/Application Support/Voice ID DNA/Voice ID DNA.app/Contents/MacOS/VoiceID" --self-test
```

The check uses a temporary home, starts the bundled server, checks the page and assets, signs in, verifies four example audiences and stops the server. It does not exercise the native window, file picker or save dialogs.
