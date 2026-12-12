# VitaGDPS 1.0 level catalog

A public catalog for the Geometry Dash 1.0 Vita loader version 01.05. Levels stay available after the creator goes offline. The Worker accepts HTTPS requests and stores validated levels in this repository. No relay or peer connection is used.

Test the catalog with **Sky Run**, a one-block demonstration level with ID `34431234`.

## Install on Vita

Install the VPK over GDAS00001. Keep the existing GD1 data and back up your saves. Copy the operator-provided cloud.txt to ux0:data/GD1/cloud.txt and restart. SELECT shows configuration status. A URL alone allows browsing and downloading. A second line containing an individual creator code enables Share Level. Keep that file private.

Open Search and enter a title or ID. Most Recent lists the catalog. Use Get It to download. To publish, name and verify a level and use Share Level. The level, description and assigned creator name become public in Git history. An empty result can display the game's original connection error. Search results can remain cached in the game. Try a different query or relaunch.

## Deploy once as the repository owner

1. Use a computer with Python 3.10+, Node.js 24 and npm. Set up a workers.dev subdomain in your Cloudflare account. The script deploys the Worker named vitagdps-1p0. Check that name is available in your account.
2. [Create a fine-grained GitHub token](https://github.com/settings/personal-access-tokens/new) limited to **OtterGamingGH/VitaGDPS-1p0-LEVELDATA**. Choose Only select repositories and grant Contents read and write. Leave workflow and administration permissions off. Use an expiration date. GitHub token permissions cover the selected repository, so protect the token.
3. From the project root run the following. Inspect the script before entering a secret. The script opens Cloudflare login, asks for the token in a hidden local prompt, deploys the Worker and creates the first creator code.

   ```sh
   cd worker
   python3 setup.py
   ```

4. Copy the private file printed by setup to the creator's Vita. The file at ~/.vitagdps-1p0/cloud.txt contains just the URL and can be shared with readers. Never distribute the entire configuration folder. Back it up privately and manage creators from this same computer.
5. Check GET /health for configuration, then test POST /search against GitHub using the deployed origin. The health endpoint alone does not test repository permissions.

   ```sh
   curl -fsS "$(head -1 ~/.vitagdps-1p0/cloud.txt)/search" --data-raw '0|'
   ```

Use `python3 setup.py invite` for another creator, `python3 setup.py rotate` to replace a leaked code, or `python3 setup.py revoke` to block uploads from one code. Rerun deploy to replace the GitHub token. The active creator hashes are kept in the CREATORS Worker secret. Losing the local registry and redeploying resets the creator list. The GitHub token is passed via a temporary secrets file and stored as GH_TOKEN in Cloudflare.

## Moderation and limits

- The Worker accepts only search, download and publish operations. Clients cannot choose the branch, file path, commit message or author name. Levels have content-derived numeric IDs. Repeating an upload returns the same ID. Conflicts fail without forcing the branch. Retry once after a conflict.
- To delist a level, set `"hidden":true` on its entry in levels/index.json. Keep the entry to reserve its ID. Public files, Git history and previous downloads remain visible. Delete the file separately if needed. The Worker catalog can take 20 seconds to refresh.
- Uploads require an individual code. Limits are four upload attempts per minute per IP and per code at each Cloudflare location, ten accepted levels per creator per UTC day and 100 total per UTC day. Reads are limited to 60 per IP per minute per location. GitHub API limits still apply. The 2,000 entry catalog is intended for a small community.
- Only simple 1.0 levels with the seven standard settings, up to 5,000 objects and 96 KiB of geometry are accepted. Syntax checks do not prove playability. The Worker cannot independently verify a completion. There are no ratings, difficulty filters, account services or leaderboards.
- Test with `node worker/test.mjs`. Tests use simulated GitHub responses and never write live data. The mock TLS listener is only for local development.
