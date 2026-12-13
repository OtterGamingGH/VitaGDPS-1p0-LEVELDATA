# VitaGDPS-1p0 Level Catalog

This repository serves community levels to the Geometry Dash 1.0 client on PlayStation Vita and PS TV. The client downloads the catalog directly from GitHub over HTTPS. Public browsing and downloads work without a token or a separate server.

[Client source and setup](https://github.com/OtterGamingGH/VitaGDPS-1p0) · [Experimental client prerelease](https://github.com/OtterGamingGH/VitaGDPS-1p0/releases/tag/VitaGDPS-1p0)

## Find and play levels

Open **More Games** or **Editor → Search** in the client. Choose **Most Recent** to browse the catalog or search by title or VitaGDPS ID. Open a level and select **Get It**. GitHub and the game can cache earlier results. An empty search may show the original connection error, and the original ranking and difficulty filters are unavailable.

## Published levels

This snapshot lists the 20 levels available after the catalog cleanup. [Browse data](levels/browse.txt) and [per-level totals](levels/stats.json) show the live catalog.

| VitaGDPS ID | Level | Creator | Difficulty |
| --- | --- | --- | --- |
| `261212001` | Level Easy | Cody | Normal |
| `261212002` | Michi Tribute | OtterGamingGH | Harder |
| `261212003` | stereo madness v2 | IIINePtunEIII | Normal |
| `261212004` | Back on Track v2 | IIINePtunEIII | Hard |
| `261212005` | Polargeist v2 | IIINePtunEIII | Hard |
| `261212006` | Dry out v2 | IIINePtunEIII | Harder |
| `261212007` | Base After Base v2 | IIINePtunEIII | Harder |
| `261212008` | Cant let go v2 | IIINePtunEIII | Insane |
| `261212009` | Jumper v2 | IIINePtunEIII | Insane |
| `261212011` | express world | chad | Hard |
| `261212012` | The first labour | Carbonelite | Harder |
| `261212013` | The first 3 Trials | Carbonelite | Harder |
| `261212014` | TRI STEP | Phenoix | Hard |
| `261212015` | the red carpet | hitman bdb | Hard |
| `261212016` | ProtoType 3 | Denny | Harder |
| `261212017` | 1 | Cody | Hard |
| `261212018` | auto | ferflappender | Normal |
| `261212019` | Dreamland | Scanbrux | Hard |
| `261212020` | Back on Track RM | ZenthicAlpha | Normal |
| `261212021` | Polargeist v01 | Mixroid | Hard |

### Compatibility and playtesting

The catalog focuses on early levels and conversions reviewed for Geometry Dash 1.0. We removed 54 levels authored in later releases because their layouts could rely on newer physics even when built with classic objects. A successful import or opening test leaves full clears and input timing to verify. Back on Track RM’s conversion keeps the original creator credit and omits the later user coins.

If a section seems impossible or unexpectedly tight, open a [catalog issue](https://github.com/OtterGamingGH/VitaGDPS-1p0-LEVELDATA/issues) with the VitaGDPS ID, the approximate percent, and the obstacle or input involved. A screenshot or clip and whether you used hardware or Vita3K can help reproduce it.

## Player activity

Likes and difficulty votes use the same token as submissions. Each action opens a **public issue** linked to your GitHub account. See [per-level totals](levels/stats.json) for public likes and downloads. GitHub Actions rebuilds this file from the saved votes in [index.json](levels/index.json). The updated loader records successful downloads locally and asks once before sharing downloads as public issues when a token is present. The choice is saved in `ux0:data/vitagdps/count-downloads.txt` (yes, including existing empty files) or `private-downloads.txt` (no). Remove both files to choose again. Anonymous downloads stay local.

The workflow accepts issue bodies such as `VITA1 261212001 like`, `VITA1 11940 rating 2` and `VITA1 11940 download`. Each account counts once per level for each activity. A new vote replaces the old rating. These are self-reported counts. The last five fields of [browse.txt](levels/browse.txt) are difficulty, downloads, likes, vote count and rating sum. Difficulty goes from 1 (Easy) to 5 (Insane). Assigned ratings take priority over the rounded community average. Michi Tribute is Harder by author request.

## Level IDs

Catalog IDs use `YYMMDDNNN`. The first six digits are the upload date on VitaGDPS in UTC and the last three distinguish uploads from the same day. Archived entries use the date they first appeared in this repository. For new submissions, the date comes from the creation time of the GitHub issue. Search the catalog by level name or current ID. Entries with a `legacyId` also accept that ID for direct downloads and votes while the entry is active.

## Submit a level

1. Create a GitHub token on your own account. If you own this repository, use a fine-grained token limited to this repository with **Issues read and write**. For a regular player, use a classic personal access token with only **public_repo**. GitHub limits fine-grained token contributions to repositories the user can manage, and the classic scope covers public repositories accessible to your account.
2. Save just the token in `ux0:data/vitagdps/github-token.txt`. It is stored as plain text, so keep the file private and exclude it from shared datafiles and backups that others can access.
3. Create and verify your level, then select **Share Level**. The Vita sends the token over HTTPS to the GitHub Issues API. Press SELECT to see submission status. The original game may still display an upload error because it has no pending-review state.
4. New submissions from players publish automatically after validation. Check the issue for the level ID. The owner can retry a pending submission with `/publish`. Issues are public and published levels are credited to the submitter's GitHub login. The PSN Online ID stays local.

The new client requires a token for Share Level. Older exported `GD1v1` submissions can still be pasted as a single line into a [new GitHub issue](https://github.com/OtterGamingGH/VitaGDPS-1p0-LEVELDATA/issues/new) for automatic validation and publishing.

## Automatic publishing and retries

GitHub Actions validates new level submissions from GitHub user accounts and publishes valid levels. The daily limit is ten new levels per account, and duplicate submissions resolve to the existing level. To preview the metadata, copy its body into a text file and run `node publish.mjs --inspect submission.txt` with Node.js 22 or newer. The repository owner can comment exactly `/publish` to retry an earlier submission. The workflow uses the issue snapshot from the comment event, checks the syntax and size, commits only level files and closes the issue with the assigned ID. Look at the Actions tab if it stays open. If two jobs race, retry the failed one. No forced pushes are used.

Only the built-in Actions token needs Contents write and Issues write. Repository Actions and branch policies must allow those operations. The Vita does not need Contents write access to this repository. To take a level out of browse and search, set `hidden: true` on its entry in `levels/index.json`, run `node publish.mjs --rebuild` and commit the result. To remove the level files from the current branch as well, remove its index entry, its JSON and canonical GD1, and its legacy GD1 alias if present. Rebuild and commit the generated lists. Earlier revisions remain in Git history.

The catalog supports 2,000 entries, 10 new publications per author per UTC day, seven standard GD 1.0 settings, up to 5,000 objects, 96 KiB of geometry and under 65,000 characters per submission. Validation does not prove that a level is safe or playable. Review untrusted contributions carefully. The GitHub issue queue can still receive spam.


## Tested Neptune v2 conversions (GD 1.0)

The seven original Neptune v2 levels below were converted from user-provided `.gmd` exports and statically validated against the server's GD1 geometry validator. The table describes the base conversion. In isolated Vita3K tests the revised last blue portals restored gravity in Back on Track v2 and Cant let go v2. The latter also has a wider landing and one extra jump pad. The tested label reflects checks of the converted levels. Vita3K verification covered the two revised endings. Full clears were not verified.

| Original ID | Level | Original objects | Converted objects |
| --- | --- | ---: | ---: |
| 59767 | stereo madness v2 | 2539 | 2533 |
| 61982 | Back on Track v2 | 2104 | 2098 |
| 65106 | Polargeist v2 | 2002 | 1994 |
| 71485 | Dry out v2 | 1984 | 1977 |
| 77879 | Base After Base v2 | 2599 | 2593 |
| 79275 | Cant let go v2 | 2854 | 2846 |
| 87960 | Jumper v2 | 3924 | 3904 |

These levels are attributed to **Neptune** as the original creator. The catalog credits the original account **IIINePtunEIII**. Original RobTop IDs are recorded for attribution. The former VitaGDPS IDs still serve direct level downloads.

The converter substitutes later-version solid-block variants with 1.0 block styles, removes a small number of nonessential decorations, and converts blue gravity pads into native 1.0 gravity portals. **Blue gravity orbs are not 1.0 objects**, and the larger portal hitbox/timing is only an approximation; gameplay accuracy is not established by the object-retention percentage.

- Raw archives: [`sources/neptune-v2/`](sources/neptune-v2/)
- Reproducible converter: [`tools/convert_neptune_v2.py`](tools/convert_neptune_v2.py)
- Per-level conversion report: [`conversion-reports/neptune-v2.json`](conversion-reports/neptune-v2.json)
- The client reads `levels/browse.txt` and `levels/<id>.gd1`. The publisher maintains `levels/index.json`, `levels/catalog.txt`, and `levels/stats.json`.

When making future changes, run `python3 tools/convert_neptune_v2.py` on a clean catalogue without these seven entries then run `python3 tools/adjust_endings.py` and `node publish.mjs --rebuild`. The conversion script deliberately refuses to overwrite an existing level ID.

## Historical and community level references

See the [rated 1.0 and 1.1 index](rated-levels-1.0-1.1.md) and the [three community list references](community-list-references.md). They contain original level links, creator credits and current ratings. These reference pages are separate from the playable catalog.

The [map-pack compatibility screen](map-pack-compatibility.md) covers all 65 packs. The [list compatibility screen](list-compatibility.md) covers the three community lists and the rated 1.0 and 1.1 collections. The reports link to original levels and explain the compatibility checks.
