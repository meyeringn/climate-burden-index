"""Download Philadelphia's tract-level source data for the Climate Burden Index.

Runs on GitHub Actions (the build machine has internet access). Uses only the
Python standard library. Every request is logged to data/raw/fetch-log.txt so
a failed run can still be diagnosed from the committed log.

Mode "discover" saves each service's layer list and field names.
"""
import io, json, sys, time, traceback, urllib.request, zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
LOG = RAW / "fetch-log.txt"
UA = {"User-Agent": "climate-burden-index/1.1 (github.com/meyeringn/climate-burden-index)"}

SERVICES = {
    "eji2024": "https://onemap.cdc.gov/onemapservices/rest/services/EJI/EJI_2024_Data_Service/MapServer",
    "svi2022": "https://onemap.cdc.gov/onemapservices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/MapServer",
}
NRI_ITEM = "https://hazards.geoplatform.gov/portal/sharing/rest/content/items/e632a0478bfb4df3987ce9bec88605d2?f=json"
NRI_ZIPS = [
    "https://hazards.fema.gov/nri/Content/StaticDocuments/DataDownload//NRI_Table_CensusTracts/NRI_Table_CensusTracts_Pennsylvania.zip",
    "https://hazards.fema.gov/nri/Content/StaticDocuments/DataDownload/NRI_Table_CensusTracts/NRI_Table_CensusTracts_Pennsylvania.zip",
]
ZCTA_REL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tract20_natl.txt"


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def get(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    log(f"OK {len(data):>10} bytes  {url[:160]}")
    return data


def get_json(url):
    return json.loads(get(url).decode("utf-8"))


def try_step(name, fn):
    try:
        fn()
    except Exception as e:  # keep going; the log tells us what broke
        log(f"FAIL {name}: {type(e).__name__}: {e}")


def discover():
    out = RAW / "_discovery"
    out.mkdir(exist_ok=True)
    for key, base in SERVICES.items():
        def run(key=key, base=base):
            root = get_json(base + "?f=json")
            summary = {"service": base, "layers": []}
            for lyr in root.get("layers", []):
                meta = get_json(f"{base}/{lyr['id']}?f=json")
                summary["layers"].append({
                    "id": lyr["id"], "name": lyr.get("name"), "type": meta.get("type"),
                    "maxRecordCount": meta.get("maxRecordCount"),
                    "fields": [[f["name"], f.get("alias", ""), f.get("type", "")] for f in meta.get("fields") or []],
                })
            (out / f"{key}.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
        try_step(f"discover {key}", run)

    def nri():
        item = get_json(NRI_ITEM)
        (out / "nri-item.json").write_text(json.dumps({k: item.get(k) for k in ("title", "url", "type", "modified")}, indent=1))
        url = item.get("url")
        if url:
            root = get_json(url + "?f=json")
            lyr = (root.get("layers") or [{"id": 0}])[0]["id"]
            meta = get_json(f"{url}/{lyr}?f=json")
            (out / "nri-service.json").write_text(json.dumps({"url": url, "layer": lyr, "fields": [[f["name"], f.get("alias", "")] for f in meta.get("fields") or []]}, indent=1))
    try_step("discover nri service", nri)

    def nri_zip():
        for u in NRI_ZIPS:
            try:
                data = get(u, timeout=300)
                z = zipfile.ZipFile(io.BytesIO(data))
                names = z.namelist()
                csv_name = next(n for n in names if n.lower().endswith(".csv"))
                with z.open(csv_name) as f:
                    header = f.readline().decode("utf-8-sig").strip()
                (out / "nri-zip.json").write_text(json.dumps({"url": u, "files": names, "csv": csv_name, "header": header.split(",")}, indent=1))
                return
            except Exception as e:
                log(f"  nri zip candidate failed: {e}")
        raise RuntimeError("no NRI zip candidate worked")
    try_step("discover nri zip", nri_zip)

    def zcta():
        req = urllib.request.Request(ZCTA_REL, headers=UA)
        with urllib.request.urlopen(req, timeout=120) as r:
            head = [r.readline().decode("utf-8-sig").strip() for _ in range(3)]
        (out / "zcta-rel.json").write_text(json.dumps({"url": ZCTA_REL, "head": head}, indent=1))
        log("OK zcta header read")
    try_step("discover zcta", zcta)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "discover"
    log(f"=== start {mode} ===")
    discover()
    log(f"=== end {mode} ===")
