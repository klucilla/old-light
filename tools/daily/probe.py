"""Does every source of the daily stories answer from where this runs? Real questions, and the answer has to make sense.

Run by .github/workflows/probe-sources.yml, inside GitHub, and by hand on a PC: python tools/daily/probe.py [Worlds]
One worker per site, one request at a time in each, so no site ever sees more than one connection.
"""
import base64
import concurrent.futures as cf
import csv
import datetime as dt
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

AGENT = 'OldLight/1.0 (+https://oldlight.refute.science)'
TAP = 'REQUEST=doQuery&LANG=ADQL&FORMAT=csv&QUERY='
NOW = dt.datetime.now(dt.timezone.utc)
MJD = (NOW - dt.datetime(1858, 11, 17, tzinfo=dt.timezone.utc)).total_seconds() / 86400


def get(url, params=None, data=None, timeout=90, limit=30_000_000, headers=None):
    if params:
        url += ('&' if '?' in url else '?') + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    head = {'User-Agent': AGENT, **(headers or {})}
    if data is not None:
        data, head['Content-Type'] = json.dumps(data).encode(), 'application/json'
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=head), timeout=timeout) as r:
        return r.read(limit)


def js(*a, **k):
    return json.loads(get(*a, **k))


def picture(body):
    kinds = {b'\x89PNG': 'PNG', b'\xff\xd8\xff': 'JPEG', b'GIF8': 'GIF', b'SIMPLE': 'FITS', b'RIFF': 'WebP', b'\x1f\x8b': 'gzip', b'II*\0': 'TIFF', b'MM\0*': 'TIFF'}
    for start, name in kinds.items():
        if body.startswith(start):
            return f'{name}, {len(body) / 1000:.0f} kB'
    raise ValueError(f'not a picture: {body[:60]!r}')


def ztf_nights():
    since = NOW - dt.timedelta(days=62)
    jd = MJD + 2400000.5 - 62
    rows = list(csv.DictReader(io.StringIO(get('https://irsa.ipac.caltech.edu/TAP/sync', {
        'FORMAT': 'csv', 'QUERY': f"select ipac_pub_date, count(*) as n from ztf.ztf_current_meta_sci where obsjd > {jd:.1f} and ipac_gid = 1 group by ipac_pub_date"}).decode())))
    opened = sorted({r['ipac_pub_date'][:10] for r in rows})
    if not opened or opened[-1] < (NOW - dt.timedelta(days=4)).strftime('%Y-%m-%d'):
        raise ValueError(f'no recent night: {opened[-3:]}')
    return f'{len(rows)} public exposures since {since:%Y-%m-%d}, last opening day {opened[-1]}'


def ztf_photo():
    jd = MJD + 2400000.5 - 61
    for back in range(6):  # a cloudy night has no photo: go one more night back
        rows = list(csv.DictReader(io.StringIO(get('https://irsa.ipac.caltech.edu/TAP/sync', {
            'FORMAT': 'csv', 'QUERY': f'select field, ccdid, qid, filtercode, imgtypecode, filefracday, ra, dec, obsdate, ipac_pub_date from ztf.ztf_current_meta_sci where obsjd > {jd - back - 1:.2f} and obsjd < {jd - back:.2f} and ipac_gid = 1 and ccdid = 8 and qid = 2'}).decode())))
        if rows:
            break
    r = rows[-1]
    day = r['filefracday']
    name = f"ztf_{day}_{int(r['field']):06d}_{r['filtercode']}_c{int(r['ccdid']):02d}_{r['imgtypecode']}_q{r['qid']}_sciimg.fits"
    body = get(f'https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{day[:4]}/{day[4:8]}/{day[8:]}/{name}', {'center': f"{r['ra']},{r['dec']}", 'size': '1arcmin', 'gzip': 'false'})
    return f"photo of {r['obsdate'][:10]}, public since {r['ipac_pub_date'][:10]}: {picture(body)}"


STATE = {}


def alerce_ztf():
    items = js('https://api.alerce.online/ztf/v1/objects', {'classifier': 'stamp_classifier', 'class': 'SN', 'probability': 0.7, 'firstmjd': f'{MJD - 6:.2f}', 'order_by': 'probability', 'order_mode': 'DESC', 'page_size': 5, 'count': 'false'})['items']
    oid = STATE['oid'] = items[0]['oid']
    seen = js(f'https://api.alerce.online/ztf/v1/objects/{oid}/detections')
    STATE['candid'] = next(d['candid'] for d in seen if d.get('has_stamp'))
    return f"{len(items)} young objects, the first is {oid}, last seen {MJD - items[0]['lastmjd']:.1f} days ago, {len(seen)} detections"


def alerce_ztf_stamp():
    return ', '.join(f"{k} {picture(get('https://avro.alerce.online/get_stamp', {'oid': STATE['oid'], 'candid': STATE['candid'], 'type': k, 'format': 'png'}))}" for k in ('science', 'template'))


def alerce_ztf_fits():
    return picture(get('https://avro.alerce.online/get_stamp', {'oid': STATE['oid'], 'candid': STATE['candid'], 'type': 'science', 'format': 'fits'}))


def vsx(base):
    def ask():
        text = get(f'https://{base}/viz-bin/asu-tsv', {'-source': 'B/vsx/vsx', '-out.max': 50, '-out': 'OID,Name,RAJ2000,DEJ2000,Type,max,min', 'max': '<8', 'min': '>14', 'V': '==0'}).decode('utf-8', 'replace')
        rows = [line for line in text.splitlines() if line.strip() and not line.startswith('#')][3:]
        if not rows:
            raise ValueError(text[:80])
        return f"{len(rows)} known variable stars, the first is {rows[0].split(chr(9))[1].strip()}"
    return ask


def alerce_rubin():
    base = 'https://api-lsst.alerce.online/'
    items = js(base + 'object_api/list_objects', {'survey': 'lsst', 'n_det': 3, 'order_by': 'lastmjd', 'order_mode': 'DESC', 'page_size': 5})['items']
    oid = items[0]['oid']
    seen = js(base + 'lightcurve_api/detections', {'survey_id': 'lsst', 'oid': oid})
    m = next(d for d in seen if d.get('has_stamp', True))
    m = m.get('measurement_id') or m.get('candid')
    body = get(base + 'stamps_api/stamp', {'oid': oid, 'measurement_id': m, 'stamp_type': 'cutoutScience', 'file_format': 'png', 'survey_id': 'lsst'})
    return f"{len(items)} objects, last seen {MJD - items[0]['lastmjd']:.1f} days ago, stamp {picture(body)}"


def bts():
    since = NOW - dt.timedelta(days=60)
    text = get('https://sites.astro.caltech.edu/ztf/bts/explorer.php', {'f': 's', 'subsample': 'sn', 'classstring': '', 'startpeakdate': f'{since:%Y-%m-%d}', 'format': 'csv'}).decode()
    rows = list(csv.DictReader(io.StringIO(text.strip())))
    if not rows or 'RA' not in rows[0]:
        raise ValueError(text[:80])
    return f'{len(rows)} supernovas with a peak since {since:%Y-%m-%d}'


def starglass():
    base = 'https://api.starglass.cfa.harvard.edu/public/dasch/dr7/'
    lines = js(base + 'querycat', data={'refcat': 'apass', 'ra_deg': 239.87567, 'dec_deg': 25.92017, 'radius_arcsec': 20})
    row = dict(zip(lines[0].split(','), lines[1].split(',')))
    curve = js(base + 'lightcurve', data={'refcat': 'apass', 'gsc_bin_index': int(row['gsc_bin_index']), 'ref_number': int(row['ref_number'])})
    plates = js(base + 'queryexps', data={'ra_deg': 239.87567, 'dec_deg': 25.92017})
    head = plates[0].split(',')
    good = [p for p in (dict(zip(head, line.split(','))) for line in plates[1:]) if p['wcssource'] == 'imwcs' and p['mosdate']]
    p = good[len(good) // 2]
    cut = js(base + 'cutout', data={'plate_id': f"{p['series']}{int(p['platenum']):05d}", 'solution_number': int(p['solnum']), 'center_ra_deg': 239.87567, 'center_dec_deg': 25.92017})
    return f"{len(lines) - 1} stars, light curve of {len(curve) - 1} rows, {len(plates) - 1} plates of T CrB, photo of plate {p['series']}{p['platenum']}: {picture(base64.b64decode(cut))}"


def sbdb():
    since = NOW - dt.timedelta(days=182)
    r = js('https://ssd-api.jpl.nasa.gov/sbdb_query.api', {'fields': 'pdes,class,H,condition_code,first_obs,data_arc', 'sb-kind': 'a', 'sb-group': 'neo', 'sb-cdata': json.dumps({'AND': [f'first_obs|GT|{since:%Y-%m-%d}']})})
    return f"{r['count']} near-Earth asteroids first seen since {since:%Y-%m-%d}"


def horizons():
    r = js('https://ssd.jpl.nasa.gov/api/horizons.api', {'format': 'json', 'COMMAND': "'99942;'", 'OBJ_DATA': 'NO', 'MAKE_EPHEM': 'YES', 'EPHEM_TYPE': 'OBSERVER', 'CENTER': '500', 'START_TIME': f'{NOW:%Y-%m-%d}', 'STOP_TIME': f'{NOW + dt.timedelta(days=1):%Y-%m-%d}', 'STEP_SIZE': '1d', 'QUANTITIES': "'1,9,20'", 'CSV_FORMAT': 'YES'})['result']
    return 'Apophis today: ' + ' '.join(r.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()[0].split())[:80]


def skybot():
    text = get('https://ssp.imcce.fr/webservices/skybot/api/conesearch.php', {'-ep': f'{MJD + 2400000.5:.4f}', '-ra': 100, '-dec': 23, '-bd': 0.3, '-mime': 'text', '-output': 'basic', '-loc': 'I41', '-from': 'OldLight'}).decode()
    if '# Flag: 1' not in text:
        raise ValueError(text[:80])
    return f"{sum(1 for line in text.splitlines() if line and not line.startswith('#'))} asteroids in a patch of sky now"


def nasa():
    return f"{get('https://exoplanetarchive.ipac.caltech.edu/TAP/sync', {'query': 'select count(*) from pscomppars', 'format': 'csv'}).decode().split()[-1]} planets"


def exoplanet_eu():
    text = get('https://exoplanet.eu/catalog/csv/', timeout=180).decode()
    return f'{len(text.splitlines()) - 1} rows'


def oec():
    return picture(get('https://github.com/OpenExoplanetCatalogue/oec_gzip/raw/master/systems.xml.gz'))


def perseverance():
    r = js('https://mars.nasa.gov/rss/api/', {'feed': 'raw_images', 'category': 'mars2020', 'feedtype': 'json', 'num': 3, 'page': 0, 'order': 'sol desc'})
    path = js('https://mars.nasa.gov/mmgis-maps/M20/Layers/json/M20_waypoints_current.json')['features'][-1]['properties']
    photo = r['images'][0]
    return f"{r['total_images']} raw photos, newest of sol {photo['sol']}, {photo['date_taken_utc'][:10]}, {picture(get(photo['image_files']['medium']))}; rover at {path['lon']:.4f}, {path['lat']:.4f}"


def landing():
    r = js('https://mars.nasa.gov/rss/api/', {'feed': 'raw_images', 'category': 'mars2020', 'feedtype': 'json', 'ver': '1.2', 'num': 100, 'page': 0, 'order': 'sol asc', 'search': 'LCAM'})
    photo = r['images'][0]
    return f"{len(r['images'])} photos of the descent in the list, the first of sol {photo['sol']}: {picture(get(photo['image_files']['medium']))}"


def whole_path():
    stops = js('https://mars.nasa.gov/mmgis-maps/M20/Layers/json/M20_waypoints.json')['features']
    if len(stops) < 100:
        raise ValueError(f'only {len(stops)} stops')
    return f"{len(stops)} stops of the rover, from sol {stops[0]['properties']['sol']} to {stops[-1]['properties']['sol']}"


ORBIT = 'ESP_058930_1985_COLOR'  # HiRISE, from before the landing


def orbit_list():
    r = js('https://stac.astrogeology.usgs.gov/api/collections/mro_hirise_uncontrolled_observations/items', {'bbox': '77.2325,18.4354,77.2329,18.4358', 'datetime': '2005-01-01T00:00:00Z/2021-02-18T00:00:00Z', 'limit': 100})
    one = next((f for f in r['features'] if ORBIT in f['id']), None)
    if not one:
        raise ValueError(f"{ORBIT} is not among {[f['id'] for f in r['features']][:5]}")
    return f"{len(r['features'])} photos from orbit before the landing, {one['id']} of {str(one['properties'].get('datetime') or one['properties'].get('start_datetime'))[:10]}"


def orbit_piece():
    url = f'https://astrogeo-ard.s3-us-west-2.amazonaws.com/mars/mro/hirise/uncontrolled/{ORBIT}/{ORBIT}.tif'
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': AGENT, 'Range': 'bytes=0-65535'}), timeout=60) as r:
        if r.status != 206:  # the whole file is 907 MB: never read it
            raise ValueError(f'HTTP {r.status}, and not a piece')
        body, whole = r.read(65536), r.headers['Content-Range']
    if body[:3] != b'II+' or len(body) != 65536:
        raise ValueError(f'{len(body)} bytes, {body[:8]!r}')
    return f'HTTP 206, {len(body)} bytes of a BigTIFF, {whole}'


def hips(survey, ra, dec, fov, extra=None):
    return lambda: picture(get('https://alasky.cds.unistra.fr/hips-image-services/hips2fits', {'hips': survey, 'ra': ra, 'dec': dec, 'fov': fov, 'width': 300, 'height': 300, 'format': 'jpg', **(extra or {})}))


def lroc():
    text = get('https://lroc.im-ldi.com/news_tags/PDS%20Release').decode('utf-8', 'replace')
    if 'PDS' not in text:
        raise ValueError(text[:80])
    return f'page of the releases, {len(text) / 1000:.0f} kB'


def tepcat():
    """A fourth list of planets that the owner wants. On 30 December 2026 its server refused every connection from his computer."""
    rows = list(csv.reader(io.StringIO(get('https://www.astro.keele.ac.uk/jkt/tepcat/allplanets-csv.csv', timeout=60).decode('utf-8', 'replace'))))
    if len(rows) < 1000 or 'System' not in rows[0][0]:
        raise ValueError(f'{len(rows)} lines, and the first one is {rows[:1]}'[:120])
    return f'{len(rows) - 1} planets, {len(rows[0])} columns'


def ctx():
    """Three blocks of 4,096 lines of old photos of Mars, 21 MB each, as the search of Worlds would ask for them. Only the lines, never a whole photo."""
    said, wide = [], 5056
    for name in ('mrox_0234/data/P12_005636_1757_XI_04S060W', 'mrox_0231/data/P12_005600_2065_XN_26N162W', 'mrox_0231/data/P12_005602_1815_XN_01N213W'):
        url, start = f'https://planetarydata.jpl.nasa.gov/img/data/mro/ctx/{name}.IMG', time.time()
        body = get(url, headers={'Range': f'bytes={wide}-{wide * 4097 - 1}'}, timeout=300)
        if len(body) != wide * 4096:
            raise ValueError(f'{len(body)} bytes: it did not send only the lines')
        said.append(f'{len(body) / 1e6:.0f} MB in {time.time() - start:.0f} s')
        time.sleep(1)
    return ', '.join(said)


def page(url, word):
    """A small page of a service, with the word that it has when it works."""
    def ask():
        text = get(url, timeout=60, limit=200_000).decode('utf-8', 'replace')
        if word not in text:
            raise ValueError(f'without {word!r}: {text[:80]}')
        return f'{word}, {len(text) / 1000:.1f} kB'
    return ask


def ptf_photos():
    """The list of public PTF photos of one place in 90 days. This part of IRSA is slow: up to 3 minutes in a day of 2027."""
    rows = list(csv.DictReader(io.StringIO(get('https://irsa.ipac.caltech.edu/ibe/search/ptf/images/level1', {
        'POS': '210.80,54.35', 'INTERSECT': 'CENTER', 'ct': 'csv', 'columns': 'obsmjd,filter,seeing', 'where': 'obsmjd>55000 and obsmjd<55090'}, timeout=240).decode())))
    nights = {int(float(r['obsmjd'])) for r in rows}
    return f'{len(rows)} photos in {len(nights)} nights'


def nasa_vsx():
    """The copy of VSX at HEASARC, by the TAP that they document: the list that Stars asks for every day, whole, and the day of its edition."""
    text = get('https://heasarc.gsfc.nasa.gov/xamin/vo/tap/sync', {'REQUEST': 'doQuery', 'LANG': 'ADQL', 'FORMAT': 'text/plain', 'QUERY': 'SELECT source_number, name FROM aavsovsx WHERE max_mag < 13.5 AND min_mag > 14 AND variability_flag = 0'}, timeout=60, limit=8_000_000).decode('utf-8', 'replace')
    said, rows = text.partition('Number of rows:')[2].split(), [line for line in text.splitlines() if line.split('|')[0].strip().isdigit()]
    if not said or int(said[0]) != len(rows) or len(rows) < 10_000:
        raise ValueError(f'{len(rows)} rows, and it says {said[:1]}')
    page = ' '.join(get('https://heasarc.gsfc.nasa.gov/W3Browse/all/aavsovsx.html', timeout=60, limit=3_000_000).decode('utf-8', 'replace').split())
    return f"{len(rows)} variable stars, last updated on {page.partition('last updated on ')[2][:16] or '?'}"


SITES = [
    [('TEPCat', 'TEPCat', tepcat)],
    [('Planets', 'NASA Exoplanet Archive', nasa)],
    [('Planets', 'Exoplanet.eu', exoplanet_eu)],
    [('Planets', 'Open Exoplanet Catalogue', oec)],
    [('Witness', 'IRSA: which ZTF nights opened', ztf_nights), ('Witness', 'IRSA: a ZTF photo', ztf_photo), ('PTF', 'IRSA: the list of PTF photos', ptf_photos)],
    [('Witness', 'Bright Transient Survey', bts)],
    [('Witness, Stars', 'ALeRCE: ZTF alerts', alerce_ztf), ('Witness, Stars', 'ALeRCE: ZTF stamps', alerce_ztf_stamp), ('Stars', 'ALeRCE: a ZTF stamp in FITS', alerce_ztf_fits)],
    [('Witness, Stars', 'ALeRCE: Rubin alerts and stamps', alerce_rubin)],
    [('Stars', 'Harvard plates (StarGlass)', starglass)],
    [('Stars', 'VSX, in the copy of VizieR at Harvard', vsx('vizier.cfa.harvard.edu'))],
    [('Stars', 'VSX, in the copy of VizieR at the CDS', vsx('vizier.cds.unistra.fr'))],
    [('Stars', 'VSX, in the copy of VizieR in South Africa', vsx('vizier.idia.ac.za'))],
    [('Asteroids', 'JPL small-body database', sbdb)],
    [('Asteroids', 'JPL Horizons', horizons)],
    [('Asteroids', 'SkyBoT', skybot)],
    [('Worlds', 'Perseverance photos and path', perseverance), ('Worlds', 'Perseverance: every stop of the path', whole_path), ('Worlds', 'Perseverance: the descent', landing)],
    [('Worlds', 'USGS: which HiRISE photos cover the place', orbit_list)],
    [('Worlds', 'USGS: a piece of a HiRISE photo', orbit_piece)],
    [('Worlds', 'LROC releases', lroc)],
    [('NASA', 'VSX, in the copy of HEASARC', nasa_vsx)],
    [('Next', 'ASAS-SN Sky Patrol V3', page('https://asassn-v3.ifa.hawaii.edu/v3/status', 'status'))],
    [('Next', 'ALeRCE: Rubin by TAP', page('https://tap.alerce.online/tap/availability', 'true'))],
    [('Next', 'APPLAUSE: the service', page('https://www.plate-archive.org/tap/availability', 'true'))],  # its database is asked only by check-keys, once every 30 minutes at most
    [('New', 'Gaia DR4: its planet candidates, at ESA', page(f"https://gea.esac.esa.int/tap-server/tap/sync?{TAP}{urllib.parse.quote('SELECT COUNT(*) AS n FROM gaiadr4.gaia_exoplanet_candidates')}", '9595'))],
    [('New', 'CATCH: its queue', page('https://catch-api.astro.umd.edu/status/queue', 'depth'))],
    [('New', 'SkyMapper DR4: tables, in the copy at the MAST', page(f"https://mast.stsci.edu/vo-tap/api/v0.1/skymapperdr4/sync?{TAP}{urllib.parse.quote('select top 1 image_id, filter, exp_time from dr4.images')}", 'image_id'))],
    [('New', 'SkyMapper DR4: at SkyMapper', page(f"https://api.skymapper.nci.org.au/public/tap/sync?{TAP}{urllib.parse.quote('select top 1 image_id, filter, exp_time from dr4.images')}", 'image_id'))],
    [('New', 'ASAS: one light curve', page('https://www.astrouw.edu.pl/cgi-asas/asas_cgi_get_data?131441-3839.1,asas3', 'All Sky Automated Survey'))],
    [('New', 'SuperWASP, at the NASA Exoplanet Archive', page('https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+sourceid,obsstart,obsstop,npts+from+superwasptimeseries+where+dec+between+-81.447+and+-81.444+and+ra+between+198.80+and+198.83&format=csv', '1SWASP')),
     ('New', 'KELT, at the NASA Exoplanet Archive', page('https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+kelt_sourceid,obsstart,obsstop,npts+from+kelttimeseries+where+dec+between+-16.27+and+-16.26+and+ra+between+117.15+and+117.17&format=csv', 'KELT'))],
    [('New', 'THEMIS: the site', page('https://themis.mars.asu.edu/', 'THEMIS'))],
    [('Mars', 'NASA PDS: lines of CTX photos', ctx)],
    [('All', 'CDS: Digitized Sky Survey', hips('CDS/P/DSS2/color', 83.82, -5.39, 0.5)), ('Worlds', 'CDS: Mars from orbit', hips('CDS/P/Mars/MRO-CTX', 77.2327, 18.4356, 0.05))],
    [('All', 'Legacy Survey pictures', lambda: picture(get('https://www.legacysurvey.org/viewer/cutout.jpg', {'ra': 180, 'dec': 20, 'layer': 'ls-dr10', 'pixscale': 1, 'size': 64})))],
    [('Planets, Stars', 'STScI: Palomar plates', lambda: picture(get('https://archive.stsci.edu/cgi-bin/dss_search', {'v': 'poss1_red', 'r': 180, 'd': 20, 'e': 'J2000', 'h': 5, 'w': 5, 'f': 'gif'}, timeout=120)))],
]


def ask(checks):
    out = []
    for module, name, check in checks:
        for turn in range(2):  # one more try, a minute later
            start = time.time()
            try:
                ok, said = True, check()
            except urllib.error.HTTPError as e:
                ok, said = False, f'HTTP {e.code}: {e.read(120).decode("utf-8", "replace")}'
            except Exception as e:  # noqa: BLE001 any failure is an answer here
                ok, said = False, f'{type(e).__name__}: {e}'
            spent = time.time() - start
            if ok or turn:
                break
            time.sleep(60)
        out.append((ok, module, name, spent, ' '.join(str(said).split())[:200].replace('|', '/'), turn + 1))
    return out


def main():
    only = ' '.join(sys.argv[1:]).strip()  # one project, or all of them
    sites = [s for s in ([c for c in site if only in c[0] and (only or c[0] not in ('TEPCat', 'Mars', 'Next', 'New', 'PTF', 'NASA'))] for site in SITES) if s]  # not sources of ours yet, so their silence is no alarm
    if not sites:
        sys.exit(f'no source for {only!r}')
    with cf.ThreadPoolExecutor(len(sites)) as pool:
        rows = [row for part in pool.map(ask, sites) for row in part]
    lines = ['| | For | Source | Seconds | Tries | Answer |', '| --- | --- | --- | ---: | ---: | --- |']
    lines += [f"| {'yes' if ok else 'NO'} | {module} | {name} | {spent:.1f} | {tries} | {said} |" for ok, module, name, spent, said, tries in rows]
    text = f"{sum(r[0] for r in rows)} of {len(rows)} answered, {NOW:%Y-%m-%d %H:%M} UTC\n\n" + '\n'.join(lines) + '\n'
    print(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(text)
    return 0 if all(r[0] for r in rows) else 1


if __name__ == '__main__':
    sys.exit(main())
