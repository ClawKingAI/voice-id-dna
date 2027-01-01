# Open Voice ID DNA

If you want your AI agent to write a first draft, [start with this prompt](../README.md#start-with-your-ai-agent). You can also choose Copy agent prompt at the top of the owner's Overview. It copies instructions only. Paste them into an agent that can run local commands.

Studio is the optional place to inspect those patterns, compare two drafts and approve corrections. Start in Demo to try a change without importing your own writing.

If you already imported your samples, choose My writing, select an audience, open Writing profile and choose Download profile JSON. Give your agent the local file path and ask it to follow [the setup guide](../START-HERE.md) with this existing profile. The export is a snapshot. The agent does not receive your future edits automatically.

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

Use Show folder location to see the folder on your device. On Mac, select the folder in Finder and check Get Info, then Sharing & Permissions. Remember that a file sync service may copy a local folder to another device.

## Share one audience

For a rehearsal, choose Demo, Executive memo and Staff. That invitation lets a reviewer see the fictional memos. It grants no access to My writing or other audiences. The guest sees the chosen audience as soon as the code is redeemed.

![The owner can check an invitation’s role, workspace and audience and revoke a single active reviewer](../media/team.jpg)

1. Open Team access. Enter a distinct display name and select one workspace and one audience. Review the permission summary before you create the invitation.
2. Share the local address and the one-time code privately. On Mac, File > Copy Local Studio Address copies the address without your owner code. The reviewer uses a separate browser profile on the same computer while Studio is open.
3. Use Refresh list to check for an active session. Revoke beside a name cancels that invitation or ends that individual session. It leaves saved edits and votes in place.

| Role | What it allows inside the selected audience |
| --- | --- |
| Staff | Read samples, drafts and history. Check and save drafts, submit corrections and vote in blind comparisons. |
| Editor | Staff actions plus importing samples, starting comparisons, checking proposals and recommending decisions. |
| Creator or Executive | Editor actions plus approving, rejecting, deferring and undoing changes. |
| Owner | All audiences in both workspaces. Only the owner can manage invitations, remove samples or saved drafts, reset Demo or erase My writing. |

A code expires after 15 minutes. Sessions expire after eight hours or when the server closes. Resetting Demo or erasing My writing ends guest sessions and invalidates unused invitations for that workspace. Existing downloads, backups and copies that a reviewer already saw remain outside Studio’s control. Use a trusted computer. Studio roles cannot limit what someone can read directly through your operating system account.

## Reopen a saved draft

In Draft preview, choose Apply approved edits. Edit the result if needed. A preview is temporary until you choose Save for review. Anyone invited to this same audience in this workspace can read the saved versions. No message is sent and no rule changes.

The owner can open Draft preview in the same audience and expand the entry under Saved for review. Use original puts the old draft back in the editor so you can check it against today’s rules. If a rule changed while you were editing, keep a copy of your own changes before running the preview again.

Each audience holds up to 20 saved drafts or 2 MiB, whichever comes first. When full, the owner can select Remove draft and confirm. The studio keeps existing drafts until they are removed or the workspace is cleared.

## Remove one sample

In Writing profile, choose the passage under Source writing. Read the full text if needed, then choose Remove this sample. Check the audience and confirm. Studio recalculates that profile from the remaining pieces. Corrections, saved drafts, other audiences, previous exports and backups remain separate.

## Check a Mac build without opening a window

From the project folder, run `macos/build.sh` to compile, locally sign and check the application without opening it. To check an existing build at the default location, run the following command.

```sh
"$HOME/Library/Application Support/Voice ID DNA/Voice ID DNA.app/Contents/MacOS/VoiceID" --self-test
```

The check uses a temporary home, starts the bundled server, checks the page and assets, signs in, verifies four example audiences and stops the server. It does not exercise the native window, file picker or save dialogs.

## Drafts written for David Morgan

A Studio preview or saved Studio version is unverified until it is compared with the facts David supplied. Apply "David's fact rule on every path" in the [skill](../skills/voice-id-dna/SKILL.md): a missing requested fact is written as [BLANK: ask David: <what is needed>] and asked of him, the affected piece is not finished, David's own text and protected quotations stay unchanged, and every check is rerun after an edit.
