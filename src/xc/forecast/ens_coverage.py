"""Bounded GCS historical IFS ENS availability audit. Never score partial sets."""
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.error import HTTPError

from xc.forecast.gfs import read
from xc.forecast.global_replay import schedule
from xc.forecast.leads import days
from xc.publish.outlook import history

ROOT = "https://storage.googleapis.com/ecmwf-open-data"
UNITS = {"u":"m s**-1","v":"m s**-1","t":"K"}


def spans(data,issue,lead):
    result = {}
    for line in data.splitlines():
        r = json.loads(line)
        if (r.get("type")!="pf" or r.get("levtype")!="pl" or str(r.get("levelist"))!="850"
                or r.get("param") not in UNITS):
            continue
        key = int(r["number"]),r["param"]
        start,size = r["_offset"],r["_length"]
        if (r["stream"]!="enfo" or r["date"]!=issue.strftime("%Y%m%d") or r["time"]!="0000"
                or int(r["step"])!=lead or key in result or start<0 or not 0<size<=2_000_000):
            raise ValueError("invalid index entry")
        result[key] = start,start+size-1
    if set(result)!={(i,k) for i in range(1,51) for k in UNITS}:
        raise ValueError("incomplete index")
    return result


def sample(day):
    import eccodes as ec
    issue,lead,cutoff,valid = schedule(day,3)
    url = f"{ROOT}/{issue:%Y%m%d}/00z/ifs/0p25/enfo/{issue:%Y%m%d}000000-{lead}h-enfo-ef"
    stage = "index"
    try:
        data,latest = read(url+".index")
        if not issue<=latest<=cutoff:
            return day,"late index"
        bounds = spans(data,issue,lead)
        stage = "field"
        for k,unit in UNITS.items():
            data,stamp = read(url+".grib2",bounds[1,k])
            if not issue<=stamp<=cutoff:
                return day,"late field"
            latest = max(stamp,latest)
            gid = ec.codes_new_from_message(data)
            try:
                expected = dict(shortName=k,units=unit,level=850,typeOfLevel="isobaricInhPa",
                                dataDate=int(issue.strftime("%Y%m%d")),dataTime=0,
                                validityDate=int(valid.strftime("%Y%m%d")),validityTime=1800,
                                stepType="instant",perturbationNumber=1,Nx=1440,Ny=721,numberOfMissing=0)
                if any(ec.codes_get(gid,a)!=v for a,v in expected.items()):
                    return day,"invalid metadata"
                if ec.codes_grib_find_nearest(gid,34.494033,-119.70265)[0]["distance"]>20:
                    return day,"wrong grid"
            finally:
                ec.codes_release(gid)
        return day,"sampled",latest.isoformat()
    except HTTPError as exc:
        return day,stage,str(exc.code)
    except (OSError,ValueError,KeyError,RuntimeError) as exc:
        return day,stage,str(exc)[:100]


if __name__=="__main__":
    cohort = sorted(set(days())|{r["day"] for r in history("GFS")})
    if len(cohort)!=268:
        raise ValueError("unexpected sample")
    with ThreadPoolExecutor(2) as pool:
        for result in pool.map(sample,[cohort[i*267//11] for i in range(12)]):
            print(*result,flush=True)
