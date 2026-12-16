"""Continue Watching, from the service the user picks (Skin settings -> Continue Watching from):

    trakt     Trakt: its paused playback and, for Next Up, each show's own progress (Trakt's API, POV's sign-in)
    mdblist   MDBList: POV's copy of it (POV keeps watched status and paused playback in step with MDBList)
    wetrakr   WeTrakr: its Kodi API, with the token of the WeTrakr Scrobbler add-on (script.wetrakr), which records
              everything Kodi plays - POV's streams too - so POV needn't know about WeTrakr
    pov       POV (this device): POV's own records, on this box only

Trakt and MDBList are where POV itself saves progress (its "Watched Status Provider"), so choosing one sets POV to it
too: Continue Watching then reads the same place POV writes. Nothing chosen yet: whatever POV is set to.

entries(source) gives the same thing for each: a list of dicts, newest first -
    how       "paused" (stopped part-way) or "next" (Next Up: the next aired episode of a show watched lately)
    kind      "movie" or "episode";  tmdb  the film's or the show's TMDb id;  season, episode  (episodes)
    when      seconds since 1970;  progress  % (paused);  title, eptitle, runtime (minutes), year  where known
hub.continue_items() (Six Degrees) makes the tiles from them. feed_pov() hands WeTrakr's to POV's own list code, for
Passe-partout's and Nocturne's rows (POV's In progress / Next episodes lists, run here by grid.py).

pick() is the setting itself (grid.py ?mode=cw_source); publish() puts the choice's name on Window(Home) for the skins.
Runs both inside POV's code (grid.py: POV's modules importable) and in the service (publish() only).
"""
import calendar
import datetime
import json
import time
import urllib.parse
import urllib.request

import xbmc
import xbmcaddon
import xbmcgui

ME = "plugin.video.animate.helper"
POV = "plugin.video.pov"
WETRAKR = "script.wetrakr"
WETRAKR_RELEASES = "github.com/wetrakr/wetrakr-kodi/releases"
SOURCES = ("trakt", "mdblist", "wetrakr", "pov")
LABELS = {"trakt": "Trakt", "mdblist": "MDBList", "wetrakr": "WeTrakr", "pov": "POV (this device)"}
POV_PROVIDER = {"pov": "0", "trakt": "1", "mdblist": "2"}       # POV's watched_indicators setting
NEXT_UP_DAYS = 60       # a show watched within this many days gets its next episode on Continue Watching
WT_TTL = 600            # WeTrakr's answers are kept 10 minutes (it has a daily cap), or until it scrobbles again
HOME = xbmcgui.Window(10000)


class NotReady(Exception):
    """the chosen service isn't signed in / installed: Continue Watching stays empty, the log says why"""


# ---- the choice ------------------------------------------------------------------------------------------------
def _setting(addon, key):
    try:
        return xbmcaddon.Addon(addon).getSetting(key)
    except Exception:
        return ""


def pov_provider():
    """the service POV saves progress to, as POV itself decides it (no one signed in: POV's own records)"""
    if not _setting(POV, "trakt_user") and not _setting(POV, "mdblist_user"):
        return "pov"
    return {"1": "trakt", "2": "mdblist"}.get(_setting(POV, "watched_indicators"), "pov")


def chosen():
    src = _setting(ME, "cw_source")
    return src if src in SOURCES else pov_provider()


def publish():
    """Window(Home) animate.cw.source = the choice's name, animate.cw.id = its id (the skins' setting row, and their
    Continue Watching paths, which change with it so the rows load again)"""
    src = chosen()
    if HOME.getProperty("animate.cw.id") != src:
        HOME.setProperty("animate.cw.id", src)
    if HOME.getProperty("animate.cw.source") != LABELS[src]:
        HOME.setProperty("animate.cw.source", LABELS[src])


def status(src):
    """(ready, a line on it) for the picker"""
    if src in ("trakt", "mdblist"):
        user = _setting(POV, "trakt_user" if src == "trakt" else "mdblist_user")
        return (True, f"Signed in to {LABELS[src]} in POV as {user}") if user else (False, "Not signed in - choose it to sign in")
    if src == "wetrakr":
        if not xbmc.getCondVisibility(f"System.HasAddon({WETRAKR})"):
            return False, f"WeTrakr Scrobbler isn't installed ({WETRAKR_RELEASES})"
        if not _setting(WETRAKR, "api_token") or _setting(WETRAKR, "auth_invalid") == "true":
            return False, "WeTrakr Scrobbler isn't paired - choose it to pair"
        return True, "Paired: everything Kodi plays is recorded by WeTrakr"
    return True, "Kept by POV on this device only"


def pick():
    """the skin setting: choose a service, sign in to it if need be, point POV at it"""
    dialog, now = xbmcgui.Dialog(), chosen()
    items = []
    for src in SOURCES:
        li = xbmcgui.ListItem(("✓  " if src == now else "") + LABELS[src], status(src)[1])
        items.append(li)
    i = dialog.select("Continue Watching from", items, useDetails=True, preselect=SOURCES.index(now))
    if i < 0:
        return
    src = SOURCES[i]
    if src in ("trakt", "mdblist") and not status(src)[0]:
        if not dialog.yesno(LABELS[src], f"Sign in to {LABELS[src]} in POV now?"):
            return
        try:
            from modules import myservices
            (myservices.Trakt if src == "trakt" else myservices.MDBList)().set()
        except Exception as e:
            xbmc.log(f"Animate Themes: {LABELS[src]} sign-in failed ({e})", xbmc.LOGWARNING)
        if not status(src)[0]:
            dialog.notification("Continue Watching", f"Not signed in to {LABELS[src]}: nothing changed", xbmcgui.NOTIFICATION_WARNING, 5000)
            return
    if src == "wetrakr":
        if not xbmc.getCondVisibility(f"System.HasAddon({WETRAKR})"):
            dialog.ok("WeTrakr Scrobbler isn't installed",
                      f"Install it from {WETRAKR_RELEASES} (Add-ons > Install from zip file), pair it, "
                      "then choose WeTrakr here again.")
            return
        if not status(src)[0]:
            if dialog.yesno("WeTrakr", "Pair WeTrakr Scrobbler with your WeTrakr account now?"):
                xbmc.executebuiltin(f"RunScript({WETRAKR},login)")
            dialog.notification("Continue Watching", "WeTrakr: Continue Watching fills in once it's paired", xbmcgui.NOTIFICATION_INFO, 5000)
        if _setting(WETRAKR, "scrobble_library_only") == "true":
            dialog.ok("WeTrakr", "WeTrakr Scrobbler is set to record Kodi library files only, so what you play in POV "
                      "isn't recorded. Turn off \"Only scrobble Kodi library files\" in its settings.")
    if src in POV_PROVIDER:     # POV saves progress there from now on
        try:
            xbmcaddon.Addon(POV).setSetting("watched_indicators", POV_PROVIDER[src])
        except Exception as e:
            xbmc.log(f"Animate Themes: POV's Watched Status Provider not set ({e})", xbmc.LOGWARNING)
        _pov_sync(src)
    xbmcaddon.Addon(ME).setSetting("cw_source", src)
    HOME.clearProperty("animate.cw.wt")
    publish()
    # Six Degrees' Continue Watching loads again (a new stamp); the other skins' paths carry animate.cw.id
    HOME.setProperty("sd.cw.stamp", str(int(HOME.getProperty("sd.cw.stamp") or 0) + 1))
    dialog.notification("Continue Watching", f"From {LABELS[src]}", xbmcgui.NOTIFICATION_INFO, 3000)


def _pov_sync(src):
    """POV's copy of Trakt / MDBList brought up to date now (it otherwise refreshes on its own every half hour)"""
    try:
        if src == "trakt":
            from indexers.trakt_api import trakt_sync_activities
            trakt_sync_activities()
        elif src == "mdblist":
            from indexers.mdblist_api import mdbl_sync_activities
            mdbl_sync_activities()
    except Exception as e:
        xbmc.log(f"Animate Themes: POV's {LABELS[src]} data not refreshed ({e})", xbmc.LOGWARNING)


# ---- the entries -----------------------------------------------------------------------------------------------
def epoch(s):
    """seconds since 1970 from Trakt's / MDBList's / WeTrakr's times (UTC, ...Z) or POV's own (local, no zone)"""
    if not s:
        return 0.0
    s = str(s).strip()
    utc = s.endswith("Z") or s.endswith("+00:00")
    s = s.replace("Z", "").replace("+00:00", "").replace("T", " ").split(".")[0]
    try:
        t = datetime.datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        try:
            t = datetime.datetime.strptime(s[:10], "%Y-%m-%d")
        except ValueError:
            return 0.0
    return float(calendar.timegm(t.timetuple()) if utc else time.mktime(t.timetuple()))


def entries(src):
    """Continue Watching's entries from src, newest first (see the top)"""
    return _clean({"trakt": _trakt, "mdblist": lambda: _pov_db(2), "pov": lambda: _pov_db(0), "wetrakr": _wetrakr}[src]())


def _clean(got):
    """entries with a TMDb id (as text: POV's records keep "123", TMDb and Trakt give 123 - one show, not two) and,
    for episodes, a season past the specials; newest first"""
    out = []
    for e in got:
        if not e.get("tmdb") or (e["kind"] == "episode" and not e.get("season")):
            continue
        e["tmdb"] = str(e["tmdb"])
        e.setdefault("progress", 0.0)
        out.append(e)
    out.sort(key=lambda e: e["when"], reverse=True)
    return out


def _since():
    return time.time() - NEXT_UP_DAYS * 86400


def _trakt_cached(path, params, key, hours):
    from caches.main_cache import cache_object
    from indexers.trakt_api import call_trakt
    return cache_object(call_trakt, key, [path, params], expiration=hours)


def _trakt():
    """Trakt's paused playback (POV saves it when you stop between 5 and 80 %; Nuvio and other Trakt players too), and
    Next Up: each show watched in the last NEXT_UP_DAYS days (not one hidden from progress on Trakt) whose next aired
    episode is unwatched (Trakt's own progress)"""
    from indexers import trakt_api
    if not _setting(POV, "trakt_user"):
        raise NotReady("not signed in to Trakt in POV")
    out = []
    for d in trakt_api.trakt_playback_progress() or []:
        when, progress = epoch(d.get("paused_at")), float(d.get("progress") or 0)
        if d.get("type") == "movie":
            m = d.get("movie") or {}
            out.append({"how": "paused", "kind": "movie", "tmdb": (m.get("ids") or {}).get("tmdb"), "when": when,
                        "progress": progress, "title": m.get("title", ""), "runtime": m.get("runtime"), "year": m.get("year")})
        elif d.get("type") == "episode":
            show, ep = d.get("show") or {}, d.get("episode") or {}
            out.append({"how": "paused", "kind": "episode", "tmdb": (show.get("ids") or {}).get("tmdb"), "when": when,
                        "progress": progress, "season": ep.get("season"), "episode": ep.get("number"),
                        "title": show.get("title", ""), "eptitle": ep.get("title") or "", "runtime": ep.get("runtime")})
    try:
        since = datetime.datetime.utcfromtimestamp(_since()).strftime("%Y-%m-%dT%H:%M:%S")
        watched = trakt_api.call_trakt("/sync/watched/shows", {"extended": "noseasons"}) or []
        hidden = _trakt_cached("/users/hidden/progress_watched", {"type": "show", "limit": 1000},
                               "sd_trakt_hidden_progress", 6) or []
        hidden_ids = {(h.get("show") or {}).get("ids", {}).get("trakt") for h in hidden}
        for w in watched:
            last, ids = w.get("last_watched_at") or "", (w.get("show") or {}).get("ids", {})
            if last < since or ids.get("trakt") in hidden_ids or not ids.get("tmdb"):
                continue
            # Trakt's progress for the show (its next aired, unwatched episode), cached until you watch more
            prog = _trakt_cached(f"/shows/{ids['trakt']}/progress/watched",
                                 {"hidden": "false", "specials": "false", "count_specials": "false"},
                                 f"sd_trakt_progress_{ids['trakt']}_{last}", 168) or {}
            nxt = prog.get("next_episode") or {}
            if nxt.get("season") and nxt.get("number"):
                out.append({"how": "next", "kind": "episode", "tmdb": ids["tmdb"], "when": epoch(last),
                            "season": nxt["season"], "episode": nxt["number"], "title": w["show"].get("title", ""),
                            "eptitle": nxt.get("title") or ""})
    except Exception as e:
        xbmc.log(f"Animate Themes: no Next Up from Trakt ({e})", xbmc.LOGWARNING)
    return out


def next_aired(tmdb, season, episode):
    """(season, episode) of the aired episode after season x episode (episode 0: the season's first), or None -
    from TMDb's seasons and its last aired episode, kept 12 hours"""
    from caches.main_cache import cache_object
    from indexers import tmdb_api
    from modules import settings
    show = cache_object(tmdb_api.tvshow_details, f"animate_nextaired_{tmdb}", [tmdb, settings.get_language()],
                        expiration=12) or {}
    counts = {s.get("season_number"): s.get("episode_count") or 0 for s in show.get("seasons") or []}
    last = show.get("last_episode_to_air") or {}
    aired = (last.get("season_number") or 0, last.get("episode_number") or 0)
    if episode < counts.get(season, 0):
        nxt = (season, episode + 1)
    elif counts.get(season + 1):
        nxt = (season + 1, 1)
    else:
        return None
    return nxt if nxt <= aired else None


def _pov_db(provider):
    """POV's own records of provider (2: its copy of MDBList, 0: this device): paused playback, and Next Up from the
    last episode watched of each show (shows dropped there are left out)"""
    from caches import watched_cache as ws
    if provider == 2 and not _setting(POV, "mdblist_user"):
        raise NotReady("not signed in to MDBList in POV")
    out = []
    for kind in ("movie", "episode"):
        # progress rows: (db_type, media_id, season, episode, percent, position, last_played, resume_id, title)
        for row in (ws.get_bookmarks(provider, kind) or {}).values():
            e = {"how": "paused", "kind": kind, "tmdb": row[1], "when": epoch(row[6]),
                 "progress": float(row[4] or 0), "title": row[8] or ""}
            if kind == "episode":
                e.update(season=int(row[2] or 0), episode=int(row[3] or 0))
            out.append(e)
    since = _since()
    for it in ws.get_next_episodes(provider) or []:
        when = epoch(it.get("last_played"))
        if when < since:
            continue
        try:
            nxt = next_aired(int(it["id"]), int(it["season"]), int(it["episode"]))
        except Exception:
            nxt = None
        if nxt:
            out.append({"how": "next", "kind": "episode", "tmdb": it["id"], "when": when,
                        "season": nxt[0], "episode": nxt[1]})
    return out


def _wt_get(path, query):
    base = (_setting(WETRAKR, "api_url") or "https://api.wetrakr.com").rstrip("/") + "/integrations/kodi"
    req = urllib.request.Request(f"{base}{path}?{urllib.parse.urlencode(query)}", headers={
        "Authorization": "Bearer " + _setting(WETRAKR, "api_token"), "User-Agent": "Animate Themes (Kodi)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read().decode("utf-8")
    return json.loads(raw) if raw else {}


def wetrakr_raw():
    """{"next": WeTrakr's Next Episodes, "progress": its in-progress rows}, kept WT_TTL seconds on Window(Home), or
    until WeTrakr Scrobbler scrobbles or syncs (it then changes Window(Home) WeTrakr.Widgets.Reload)"""
    if not xbmc.getCondVisibility(f"System.HasAddon({WETRAKR})"):
        raise NotReady("WeTrakr Scrobbler isn't installed")
    if not _setting(WETRAKR, "api_token") or _setting(WETRAKR, "auth_invalid") == "true":
        raise NotReady("WeTrakr Scrobbler isn't paired")
    key = HOME.getProperty("WeTrakr.Widgets.Reload")
    try:
        kept = json.loads(HOME.getProperty("animate.cw.wt") or "{}")
        if kept.get("key") == key and time.time() - kept.get("at", 0) < WT_TTL:
            return kept["data"]
    except (ValueError, KeyError):
        pass
    data = {"next": (_wt_get("/next-episodes", {"limit": 50}) or {}).get("items") or []}
    try:
        now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        data["progress"] = (_wt_get("/changes", {"since": now}) or {}).get("in_progress") or []
    except Exception as e:      # Next Up alone, then
        xbmc.log(f"Animate Themes: WeTrakr's in-progress list not read ({e})", xbmc.LOGWARNING)
        data["progress"] = []
    HOME.setProperty("animate.cw.wt", json.dumps({"key": key, "at": time.time(), "data": data}))
    return data


def _wetrakr():
    data, out = wetrakr_raw(), []
    today = datetime.date.today().isoformat()
    for row in data["progress"]:
        kind = row.get("type")
        ids = (row.get("series_ids") if kind == "episode" else row.get("ids")) or {}
        if kind not in ("movie", "episode"):
            continue
        out.append({"how": "paused", "kind": kind, "tmdb": ids.get("tmdb"), "when": epoch(row.get("updated_at")),
                    "progress": float(row.get("percent") or 0), "season": row.get("season"),
                    "episode": row.get("episode"), "title": row.get("title") or "",
                    "runtime": round(int(row.get("runtime_s") or 0) / 60) or None})
    for it in data["next"]:
        show, ep = it.get("show") or {}, it.get("episode") or {}
        if ep.get("aired") and str(ep["aired"])[:10] > today:     # not out yet
            continue
        out.append({"how": "next", "kind": "episode", "tmdb": (show.get("ids") or {}).get("tmdb"),
                    "when": epoch(it.get("last_watched_at")), "season": ep.get("season"), "episode": ep.get("number"),
                    "title": show.get("title") or "", "eptitle": ep.get("title") or ""})
    return out


# ---- WeTrakr into POV's own lists (Passe-partout, Nocturne) -----------------------------------------------------
_ORIGINALS = {}


def feed_pov(on):
    """With WeTrakr chosen, POV's In progress / Next episodes lists (run here by grid.py) show WeTrakr's: POV's
    functions that read its records are swapped for ones that read WeTrakr's. Kodi keeps this Python between calls,
    so they are put back (on=False) for every other call."""
    if not on and not _ORIGINALS:      # never swapped: nothing to put back
        return
    import importlib
    ws = importlib.import_module("caches.watched_cache")
    movies = importlib.import_module("menus.movies")
    if not _ORIGINALS:
        _ORIGINALS.update({"ws.get_bookmarks": ws.get_bookmarks, "ws.get_next_episodes": ws.get_next_episodes,
                           "ws.get_in_progress_tvshows": ws.get_in_progress_tvshows,
                           "movies.get_bookmarks": movies.get_bookmarks})
    if not on:
        ws.get_bookmarks, movies.get_bookmarks = _ORIGINALS["ws.get_bookmarks"], _ORIGINALS["movies.get_bookmarks"]
        ws.get_next_episodes = _ORIGINALS["ws.get_next_episodes"]
        ws.get_in_progress_tvshows = _ORIGINALS["ws.get_in_progress_tvshows"]
        return
    from types import MappingProxyType
    try:
        got = _clean(_wetrakr())
    except Exception as e:
        xbmc.log(f"Animate Themes: WeTrakr not read ({e})", xbmc.LOGWARNING)
        got = []
    stamp = lambda t: datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%dT%H:%M:%SZ")

    def bookmarks(_provider, mediatype):
        rows = {}
        for e in got:
            if e["how"] == "paused" and e["kind"] == mediatype:
                s, n = (e["season"], e["episode"]) if mediatype == "episode" else ("", "")
                rows[f"{e['tmdb']}_{s}_{n}"] = (mediatype, str(e["tmdb"]), s, n, str(e["progress"]), "0",
                                                stamp(e["when"]), 0, e.get("title") or "")
        return MappingProxyType(rows)

    def next_episodes(_provider):
        # POV goes on to the episode after the one given: the one before WeTrakr's next (episode 0: a season's first)
        seen, out = set(), []
        for e in got:
            if e["how"] == "next" and e["tmdb"] not in seen:
                seen.add(e["tmdb"])
                out.append({"id": str(e["tmdb"]), "last_played": stamp(e["when"]),
                            "season": int(e["season"]), "episode": int(e["episode"]) - 1})
        return out

    def in_progress_tvshows(_watched_info, _mediatype, _page_no):
        seen, out = set(), []
        for e in got:
            if e["kind"] == "episode" and e["tmdb"] not in seen:
                seen.add(e["tmdb"])
                out.append({"id": str(e["tmdb"]), "title": e.get("title") or "", "last_played": stamp(e["when"])})
        return out, 1

    ws.get_bookmarks = movies.get_bookmarks = bookmarks
    ws.get_next_episodes = next_episodes
    ws.get_in_progress_tvshows = in_progress_tvshows
