"""Incremental Pacific-day partitions. Default to a network-free estimate."""

import argparse
import gzip
import json
import secrets
import tempfile
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from pathlib import Path


from xc.flights.parse import parse_snapshots
from xc.pipeline.sample import join_days
from xc.weather.points import load_points
from xc.weather.profile import pressure_rows
from xc.weather.surface import PACIFIC, _download, surface_day
from xc.weather.synoptic import grid, height_row, normal_hours, synoptic

# Payload / saved compressed bytes per site-day, based on W3/W4, rounded.
# ERA5 reads and stores distinct UTC hours separately.
COST = {"surface": (2_570_000, 5000), "profile": (1_400_000, 4500),
        "synoptic": (295_000, 500)}


def days(start, end):
    if start > end or start.year < 2016:
        raise ValueError("expected ordered dates starting in 2016 or later")
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def era_hour(day):
    return datetime(day.year, day.month, day.day, 18, tzinfo=UTC)


def estimate(dates, providers, hours):
    unique = set()
    result = {}
    for source in providers:
        units = len(dates)
        if source == "profile":
            units *= len(hours)
        if source == "synoptic":
            for day in dates:
                t = era_hour(day)
                unique.update([t, t - timedelta(days=1)])
                for group in normal_hours(t):
                    unique.update(group)
            units = len(unique)
        payload, saved = COST[source]
        result[source] = dict(cold_bytes=units * payload,
                              storage_bytes=units * saved + len(dates) * 600)
    return result


def write(path, data):
    """Only expose a file after a complete write, even during cancellation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temp = Path(out.name)
        try:
            out.write(data)
            out.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def save(path, obj):
    write(path, gzip.compress(json.dumps(obj, allow_nan=False).encode(), mtime=0))


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def collect(root, source, day, point, hours, surface):
    if source == "synoptic":
        def cached(t, p):
            y, x = grid(p)
            path = root / "era5" / f"{y}-{x}" / f"{t:%Y%m%d%H}.json.gz"
            if not path.exists():
                save(path, height_row(t, p))
            return dict(load(path), point_id=p["point_id"])

        features, rows = synoptic(era_hour(day), point, reader=cached)
        return [features], []

    # Retain successful object reads until the entire partition is committed.
    cache = root / "pending" / source / point["point_id"] / day.isoformat()

    def fetch(url):
        path = cache / sha256(url.encode()).hexdigest()
        if path.exists():
            return path.read_bytes()
        data = _download(url)
        write(path, data)
        return data

    if source == "surface":
        rows, _ = surface_day(day, point, fetch=fetch)
    else:
        rows = []
        for row in surface:
            if row["variable"] != "terrain":
                continue
            t = datetime.fromisoformat(row["valid_utc"])
            if t.astimezone(PACIFIC).hour in hours:
                column, _ = pressure_rows(t, point, row["value"], fetch=fetch)
                rows.extend(column)
        if len(rows) != 48 * len(hours):
            raise ValueError("incomplete profile time grid")
    gaps = [{k: row[k] for k in ("valid_utc", "level_value", "variable", "quality")}
            for row in rows if row["quality"] not in ("ok", "below_terrain")]
    return rows, gaps


def run(root, dates, providers, point, hours, *, parsed=None, revision=None, reader=collect):
    """Run serially. Reuse complete partitions and retry incomplete ones."""
    results = []
    for day in dates:
        surface = None
        for source in providers:
            name = source if source != "profile" else "profile-" + "-".join(map(str, hours))
            path = root / name / point["point_id"] / f"{day}.json.gz"
            record = dict(day=str(day), source=name, point_id=point["point_id"])
            try:
                if source == "profile" and surface is None:
                    raise ValueError("surface unavailable")
                old = load(path) if path.exists() else None
                if old and not old["gaps"]:
                    data = old
                    record["status"] = "cached"
                else:
                    rows, gaps = reader(root, source, day, point, hours, surface)
                    data = dict(rows=rows, gaps=gaps)
                    save(path, data)
                    record["status"] = "partial" if gaps else "saved"
                    if not gaps:
                        cache = root / "pending" / source / point["point_id"] / str(day)
                        for obj in cache.glob("*"):
                            if obj.is_file():
                                obj.unlink()
                record.update(gaps=len(data["gaps"]), bytes=path.stat().st_size)
                if source == "surface":
                    surface = data["rows"]
                    if parsed is not None:
                        joined, = join_days(parsed, surface)
                        if joined["day"] != str(day):
                            raise ValueError("unexpected Pacific date")
                        save(root / "joined" / f"{day}.json.gz", dict(revision=revision, **joined))
            except (OSError, ValueError) as exc:
                record.update(status="failed", error=str(exc))
            results.append(record)
            root.mkdir(parents=True, exist_ok=True)
            with (root / "runs.jsonl").open("a") as log:
                print(json.dumps(record), file=log)
            print(json.dumps(record), flush=True)
    return results


def snapshots(folder, revision, dates):
    years = {day.year for day in dates}
    annual = [json.loads((folder / f"history-{year}.json").read_text()) for year in sorted(years)]
    recent = json.loads((folder / "flights.json").read_text())
    parsed = parse_snapshots(annual, recent, key=secrets.token_bytes(32), source_revision=revision)
    print(json.dumps({"snapshot_issues": len(parsed.issues)}))
    return parsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=date.fromisoformat)
    parser.add_argument("end", type=date.fromisoformat)
    parser.add_argument("--providers", nargs="+", choices=COST, default=["surface"])
    parser.add_argument("--profile-hours", nargs="+", type=int, choices=range(5, 19),
                        default=list(range(5, 19)))
    parser.add_argument("--point", default="santa_barbara", choices=load_points()[0])
    parser.add_argument("--root", type=Path, default=Path("data/history"))
    parser.add_argument("--snapshots", type=Path)
    parser.add_argument("--revision")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    dates = days(args.start, args.end)
    hours = sorted(set(args.profile_hours))
    sources = set(args.providers)
    if "profile" in sources:
        sources.add("surface")
    providers = [p for p in COST if p in sources]
    if args.snapshots and (args.point != "santa_barbara" or not args.revision or "surface" not in sources):
        parser.error("snapshot join requires Santa Barbara surface and --revision")
    print(json.dumps(estimate(dates, providers, hours)), flush=True)
    if args.execute:
        parsed = snapshots(args.snapshots, args.revision, dates) if args.snapshots else None
        records = run(args.root, dates, providers, load_points()[0][args.point], hours,
                      parsed=parsed, revision=args.revision)
        if any(r["status"] in ("failed", "partial") for r in records):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
