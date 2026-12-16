# Six Degrees: how it works

Developer notes for `skins/skin.animate.sixdegrees/` and the helper add-on it uses (`addons/plugin.video.animate.helper/`).

## The skin

`skins/skin.animate.sixdegrees/` is Six Degrees 0.9.22 by KarmaMole with POV in place of the Kodi library. The map's four
lines come from TMDb through the helper (`plugin.video.animate.helper`, modes `sd_station` / `sd_line`): Up the
director's films, Right the lead actor's, Left the second star's, Down the same year and genre - most popular
first, loaded one line at a time (Kodi 22 RC crashes when several add-on Pythons start together). Home has three
tabs: Home, Movies (where Kodi starts) and Series. The Home tab shows your collections from a Nuvio / Xperience
export (`tools/make_sd_hub.py`, data in `tools/data/`): each collection is a line of folder tiles, and a folder opens
the grid with its catalogs as tabs. A streaming service's folder shows that service's logo at the top: the helper
fetches it from TMDb once and keeps a day and a night version on the box (`addon_data/plugin.video.animate.helper/logos`,
never in the repo), with any part too dark or too pale for the theme recoloured; where that can't be made (Kodi without
Pillow, e.g. on Android) or TMDb has none (Shudder), Xperience's white logo tinted to the theme; else the folder's
name. With your own Xperience link
(Skin settings → Xperience link), everything below Continue Watching follows your Xperience layout - rows, folders, tab
order and covers - and is checked at startup and every 3 hours (`addons/plugin.video.animate.helper/hub_live.py`); the link stays on
the box. Without one, Home shows the collections it ships with, the TMDb / Trakt ones only
(`addons/plugin.video.animate.helper/hub_rules.py`). While something plays, the player's icons open the season's episodes or the other
copies, and a new copy carries on from the same point (`tools/make_sd_player.py`, `addons/plugin.video.animate.helper/sd_player.py`). Movies and Series thread every POV list
on a vertical spine (`tools/make_sd_home.py`), each line its own list, loaded the first time you reach it and kept:
Up / Down change lines (instantly once loaded; each line keeps its place), Left / Right browse, OK boards the map,
Play/Pause or Info opens the station page, and resting 5 s on a title previews its four lines. Series board a
series map (Up: the creator). Index lists POV's film lists, each opening a 2 x 10 grid. Search
(`tools/make_sd_search.py`) looks for films and series at once, a row each, every title with its year, sorted by best
match, newest, most popular or highest rated; OK opens the station page. The
station page's Play runs POV and turns into the loading view, then POV's source picker in the skin's look
(`tools/make_sd_sources.py`); on a series, Open goes to the series page (`tools/make_sd_series.py`, data from
`addons/plugin.video.animate.helper/series.py`): the show's backdrop washed into its own colour, one button to resume / start the
next episode, season posters (more than one season), the season's episodes, then cast and details. Night mode: Skin settings, first row
(`tools/night_colors.py skin.animate.sixdegrees`). Music is hidden. Shapes are drawn for the 4K GUI by
`tools/make_sd_4k.py` (run it after the other generators; needs Pillow and numpy). Kodi draws a bordered texture's
corners at one texel per skin unit (half the 4K screen's density), so the pass redraws every fixed-size shape at its
own size, lays out text-width buttons at 2x and shrinks them 50%, keeps one set of arrow badges, and ends with a list
of any rounded shape still drawn soft - new UI should leave that list empty. The OSD's Player stats page
(`tools/make_sd_stats.py`) shows live numbers that `scripts/stats.py` reads from the box while it is open: the
decoder's bitrate over the last minute, frames and drops, the HDMI output and what the TV supports, Wi-Fi and the
system. Home's Continue Watching line (`hub.continue_items`) comes from the service chosen in Skin settings →
Continue Watching from (`addons/plugin.video.animate.helper/watching.py`): Trakt, MDBList, WeTrakr or POV on this
device. It is your playback progress there - films and episodes stopped part-way, which drop off once watched (80 %) -
and Next Up: the next aired, unwatched episode of each show watched in the last 60 days (Trakt's own progress; for
MDBList and POV worked out from the last episode watched and TMDb's seasons; WeTrakr's Next Episodes; shows hidden or
dropped there are left out). POV's Up Next pop-up is a card in
the bottom-right corner (`1080i/episodes.xml`): the next episode's still and name; Play now goes on to it, Stop (or the
remote's Stop) ends the episode and goes to Home, Back hides the card and lets the episode end with nothing after it;
an ignored countdown goes on to the next episode. `tools/make_sd_4k.py` also applies two rules to every screen:
masked posters and backdrops are drawn "stretch" (Kodi crops a mask along with a "scale" image, squaring the corners
of an odd-shaped file), and the add-on lists keep their order without reloading on play / stop, with an empty folder
when their source is empty (instead of the root folder).

## Fixes to POV

Six Degrees Custom's fixes to POV live in the helper, `addons/plugin.video.animate.helper/sd_pov_hooks.py`, and wrap POV's
functions by name while it runs rather than editing its code: Back on Resume / Start over returns to the copies list on
the chosen copy; Up Next ignores a credits time of 0 (the credits databases' "no data") or one in the first half of the
episode, so it no longer opens at the start; stopping an episode yourself drops the queued next one (it played in a
loop); and the Up Next card gets the next episode's still. POV loads them through one import line at the top of its
`resources/lib/router.py`, which `pov_inject.py` adds; a POV update replaces that file, so the helper checks for
the line on every call (before any play) and `tools/deploy.sh` runs it too. If a POV update renames something a fix wraps,
that fix turns off and says so in the log ("POV hook"); POV runs as it is.
