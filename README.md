# VitaGDPS 1p1

A GitHub-only catalog for the GD1 Vita loader 01.10. The Vita reads this repository over HTTPS. Levels remain available while their creators are offline. No separate server, relay, Cloudflare account or client configuration is required for downloads.

## Play

Keep your existing ux0:data/GD1 files. Install version 01.10, open the editor menu and use Search. Try **Sky Run** or ID **34431234**. Most Recent lists the published catalog. Use Get It to download. Quick searches share one catalog. Rankings, difficulty filtering and ratings are not implemented. Empty results can display the game's original connection error. GitHub caching and in-game caching can delay updates.

## Submit a level

1. Name, create and verify your level. Use Share Level. The Vita writes a submission text file in ux0:data/GD1/. Press SELECT to see its filename and status. The game's upload screen may show an error because it has no pending-review state. Your local export is separate from publication.
2. Copy the file to your computer. [Open a level issue](https://github.com/OtterGamingGH/VitaGDPS-1p0-LEVELDATA/issues/new). Use the level name as the issue title and paste the entire single line starting with GD1v1 into the body. Do not wrap it in Markdown or attach it as a file.
3. Owner submissions are published automatically after validation. Other submissions wait for review. The issue and its contents are public. The published author is your GitHub login, truncated to 23 characters. No APK, device ID, saves or passwords are needed.

The repository owner can optionally submit issues directly from a personal Vita using a fine-grained GitHub token restricted to just this repository with **Issues read and write** and no Contents write access. Put that token alone in ux0:data/GD1/github-token.txt. It is stored as plain text. Never share that file, put it in a VPK, or give the token to players. Remove it to disable direct submission. GitHub Actions uses the issue author's GitHub identity to apply the owner rule. The PSN Online ID is only used for the local player name.

## Review and publish

GitHub Actions validates and publishes submissions opened by the repository owner. For submissions from other players, review the issue first. To preview the metadata, copy its body into a text file and run `node publish.mjs --inspect submission.txt` with Node.js 22 or newer. Comment exactly `/publish` on the issue to run the GitHub Actions workflow. The workflow uses the issue snapshot from the comment event, checks the syntax and size, commits only level files and closes the issue with the assigned ID. Look at the Actions tab if it stays open. If two jobs race, retry the failed one. No forced pushes are used.

Only the built-in Actions token needs Contents write and Issues write. Repository Actions and branch policies must allow those operations. No long-lived write token belongs on the console. To delist a level set hidden to true in its index.json entry, run `node publish.mjs --rebuild` and commit the updated levels folder. Public Git history and previous downloads remain visible.

The catalog supports 2,000 entries, 10 new publications per author per UTC day, seven standard GD 1.0 settings, up to 5,000 objects, 96 KiB of geometry and under 65,000 characters per submission. Validation does not prove that a level is safe or playable. Review untrusted contributions carefully. The GitHub issue queue can still receive spam.
