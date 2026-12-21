"""Experimental distance, first qualifying launch and multi-issue watch."""
from collections import defaultdict
from datetime import datetime
import json
from math import cos, isfinite, sin, tau
import secrets

from xc.analysis.d1 import fit
from xc.analysis.factors import REVISION
from xc.analysis.v1 import PACIFIC, season
from xc.flights.ability import pilot_history
from xc.flights.days import SITES
from xc.flights.parse import parse_snapshots
from xc.publish.outlook import history, timing, KEYS
from xc.verification.agreement import margins
from xc.verification.profiles import variants

FIELDS = {"HRRR":("speed","ridge_lapse"),"GFS":variants("GFS")["small"][0]}
CLOCK = ("sine","cosine")


def archive(root):
    snapshots = [json.loads((root/f"history-{y}.json").read_text()) for y in range(2016,2027)]
    parsed = parse_snapshots(snapshots,key=secrets.token_bytes(32),source_revision=REVISION)
    return [r for r in parsed.flights if r["site"] in SITES]


def design(row):
    angle = tau*(int(row["day"][5:7])-1)/12
    return dict(row,sine=sin(angle),cosine=cos(angle))


def samples(data,flights,year):
    ranks = {(r["day"],r["pilot_id"]):r["ability_rank"]
             for r in pilot_history(flights,freeze_day=f"{year-1}-07-01") if r["route"]=="triangle"}
    weather = {r["day"]:design(r) for r in data}
    distances, launches = [],defaultdict(list)
    for f in flights:
        day = f["day"]
        if day not in weather:
            continue
        if f["route"]=="triangle":
            distances.append(dict(weather[day],km=f["km"],ability_rank=ranks[day,f["pilot_id"]]))
        if f["km"]>=20:
            t = datetime.fromisoformat(f["launch_utc"]).astimezone(PACIFIC)
            if t.date().isoformat()!=day:
                raise ValueError("wrong Pacific date")
            launches[day].append(t.hour*60+t.minute)
    # The existing quantile fitter calls the response km. Launch targets are minutes.
    times = [dict(weather[d],km=min(minutes)) for d,minutes in sorted(launches.items())]
    return distances,times


def models(source,year,flights,baseline=False):
    features = CLOCK + (() if baseline else FIELDS[source])
    groups = samples(history(source),flights,year)
    train = [[r for r in group if season(r["day"])<year] for group in groups]
    dist = fit(train[0],features=features+("ability_rank",))
    launch = fit(train[1],levels=(.25,.5,.75),features=features)
    return dist,launch,[len({r["day"] for r in group}) for group in train]


def estimate(models,target):
    dist,launch,support = models
    result = {}
    if dist:
        values = dist(design(target),90)
        if all(isfinite(v) for v in values):
            result["triangle"] = dict(km=[round(v) for v in values],days=support[0])
    if launch:
        times = launch(design(target))
        if all(0<v<1432 for v in times):
            result["launch"] = dict(minutes=[15*round(v/15) for v in times],days=support[1])
    return result


def vote(source,day,offset,row,now):
    issue,_,cutoff,valid = timing(source,day,offset)
    if (row["day"]!=day or datetime.fromisoformat(row["issue"])!=issue
            or datetime.fromisoformat(row["valid"])!=valid
            or not issue<=datetime.fromisoformat(row["available"])<=min(now,cutoff)):
        raise ValueError("unverified vote")
    train = [r for r in history(source) if season(r["day"])<season(day)]
    keys = KEYS[source] if source=="HRRR" else FIELDS[source]
    if len(train)<40 or max(r["day"] for r in train)>=issue.date().isoformat():
        raise ValueError("insufficient prior history")
    margin,_ = margins(train,[row],keys)[0]
    if not isfinite(margin):
        raise ValueError("invalid vote")
    return margin>=0


def signals(day,offset,targets,fetch,now):
    """Use fixed upper-quartile votes on all issues, as in the agreement study."""
    if offset>3:
        return None
    votes = {}
    for source,lead in (("GFS",3),("GFS",2),("HRRR",offset)):
        if lead<offset or (source=="HRRR" and offset>1):
            continue
        key = source+str(lead)
        try:
            row = targets.get((source,day)) if lead==offset else fetch(source,day,lead)
            votes[key] = vote(source,day,lead,row,now) if row else None
        except (OSError,ValueError,RuntimeError,KeyError):
            votes[key] = None
    watch = None
    if votes.get("GFS3") is True or votes.get("GFS2") is True:
        watch = True
    elif votes.get("GFS3") is False and votes.get("GFS2") is False:
        watch = False
    count = sum(votes.values()) if len(votes)==3 and None not in votes.values() else None
    return dict(day=day,votes=votes,watch=watch,agreement=count)
