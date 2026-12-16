# Animate Themes

Kodi skins for Kodi 22 (made on CoreELEC) that browse **POV** instead of Kodi's own library. They are forks of
[KarmaMole's skins](https://github.com/KarmaMole/kodi-skins), licensed GPL-2.0-or-later like the originals.

| Skin | Add-on id | Forked from |
|---|---|---|
| **Six Degrees Custom** – films on a map: each title leads to the director's, the stars' and similar films | `skin.animate.sixdegrees` | Six Degrees 0.9.22 |
| **Passe-partout Custom** – Home's exhibition, Continue Watching, Films / Series and Search, all from POV | `skin.animate.passepartout` | Passe-partout 0.9.22 |
| **Nocturne Custom** – Nocturne with POV sections on the Films tab | `skin.animate.nocturne` | Nocturne 0.9.19 |

## Install

Like the Arctic skins: add one source, install the repository, then install a skin from it. Kodi installs
everything the skin needs with it.

1. **Settings → System → Add-ons** → turn on **Unknown sources**.
2. **Settings → File manager → Add source** → `https://saranshma.github.io/kodi-animate-themes/` → name it `animate`.
3. **Add-ons → Install from zip file** → `animate` → `repository.animate.themes.zip`.
4. **Add-ons → Install from repository → Animate Themes Repository → Look and feel → Skin** → pick a skin.
5. Say **Yes** when Kodi asks to switch to it.

Installing a skin also installs:

| Add-on | From |
|---|---|
| Animate Themes helper (`plugin.video.animate.helper`) – Six Degrees, Passe-partout | this repository |
| POV (`plugin.video.pov`) – Six Degrees, Passe-partout | its author's repository (kodifitzwell), which the Animate Themes Repository includes |
| Skin Variables, TMDb Helper, Embuary Helper | Kodi's own repository |

POV still needs setting up after it installs (its own settings: accounts, scrapers), as it would on its own.

### Continue Watching: Trakt, MDBList or WeTrakr

Every skin has **Skin settings → Continue Watching from**: **Trakt**, **MDBList**, **WeTrakr** or **POV (this
device)**. Until you choose, it follows POV's own Watched Status Provider.

- **Trakt / MDBList**: POV saves your progress there and Continue Watching reads it back. Choosing one also sets POV
  to it, and offers POV's sign-in if you aren't signed in yet.
- **WeTrakr**: needs the [WeTrakr Scrobbler](https://github.com/wetrakr/wetrakr-kodi/releases) add-on (install its zip,
  then pair it; the setting offers the pairing). It records everything Kodi plays, POV's streams included - leave its
  "Only scrobble Kodi library files" off.
- **POV (this device)**: POV's own records, on this box only.

Six Degrees shows paused films and episodes and Next Up on Home. Passe-partout's Continue watching (Films) and Next up
(Series) rows, and Nocturne's On the easel and in-progress shows, follow the same choice.

Every push to `main` publishes new versions (`1.0.<build number>`) of all add-ons, and Kodi picks them up with its
normal add-on updates. Don't install from GitHub's **Code → Download ZIP** or a folder of this repo: the `addon.xml`
files here say `1.0.0`; only the repository's zips carry the real version.

### Coming from the old add-ons

These skins used to be `skin.nocturne.custom`, `skin.passepartout.custom` and `skin.sixdegrees.custom`, with the helper
`plugin.video.ppgrid` and `repository.nocturne.custom`. The new ids are new add-ons to Kodi: install them as above,
then uninstall the old ones. Skin settings, and the helper's saved data (Xperience link, logos), start fresh.

## Repository layout

```
skins/
  skin.animate.sixdegrees/      the skins (each folder is one Kodi add-on, named by its id)
  skin.animate.passepartout/
  skin.animate.nocturne/
addons/
  plugin.video.animate.helper/  the helper the skins call: POV lists, TMDb lines, Home's collections, POV fixes
  repository.animate.themes/    the repository add-on (this repo's builds + POV's repository)
tools/
  make_*.py, sd_pill.py         generate the skins' XML and images; edit these, not the files they write
  night_colors.py               night mode colours (python3 tools/night_colors.py skin.animate.sixdegrees)
  build_repo.py                 builds the Kodi repository into dist/ (run by .github/workflows/publish.yml)
  deploy.sh                     copies a skin to a box over SSH and restarts Kodi
  coreelec/                     advancedsettings.xml for a 4K CoreELEC box
  data/                         Nuvio / Xperience collections used by make_sd_hub.py
docs/
  six-degrees.md                how Six Degrees and the helper work, and the POV fixes
```

## Development

Generated files: change the generator in `tools/`, run it, and commit both. For Six Degrees, run
`tools/make_sd_4k.py` after the other generators (needs Pillow and numpy).

Try a skin on your box before pushing (SSH key login as `root`):

```sh
echo <your box's address> > local/kodi_host   # once; git ignores it
tools/deploy.sh skin.animate.sixdegrees
KODI_HOST=<another box> tools/deploy.sh skin.animate.passepartout
```

Build the repository locally: `BUILD_NUMBER=1 python3 tools/build_repo.py` → `dist/`.

Publishing needs **Actions** enabled and **Settings → Pages → Source: GitHub Actions** on the GitHub repo.
