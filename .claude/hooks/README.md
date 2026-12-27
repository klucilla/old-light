# no-submissions

Nothing leaves this project by itself. A finding becomes a file in `modules/<folder>/drafts/`, and the owner sends it through the web form of the official site.

`no-submissions.mjs` runs before every command, file edit and web call that Claude Code makes in this repository. It stops the ones that carry an address where the Minor Planet Center (MPC) or the Transient Name Server (TNS) receives real reports. Test addresses and searches pass. Notes in Markdown, like this one, may name the addresses.

It is a barrier against mistakes, not a perfect lock: an address built in a clever enough way can still get past it. If the hook itself breaks, it also stops the tool.

Where the addresses come from:

- MPC: <https://www.minorplanetcenter.net/iau/info/commandlinesubmissions.html>. Three addresses for real reports, each with a twin for tests. None asks for a key.
- TNS: <https://www.wis-tns.org/content/tns-newsfeed> and <https://www.wis-tns.org/content/tns-getting-started>. Whatever is under `api/set` writes, whatever is under `api/get` reads, and `sandbox.wis-tns.org` is the site for practice.

The lists below are the test: `site/tests/unit/no-submissions.test.ts` reads them.

## Commands that are stopped

```stopped
echo https://minorplanetcenter.net/submit_psv
curl https://minorplanetcenter.net/submit_psv -F "source=<report.psv"
curl https://www.minorplanetcenter.net/submit_xml -F "source=<report.xml"
curl https://minorplanetcenter.net/submit_obs -F "source=<report.txt"
curl https://minorplanetcenter.net/submit%5Fpsv
curl https://minorplanetcenter.net/submit_psv_test && curl https://minorplanetcenter.net/submit_psv
curl -X POST https://www.wis-tns.org/api/set/bulk-report
curl -X POST https://www.wis-tns.org/api/set/file-upload
curl -X POST https://www.wis-tns.org/api/set/prop-period
curl -X POST https://www.wis-tns.org/api/set/something-new
curl -X POST https://www.wis-tns.org/api/bulk-report
curl https://sandbox.wis-tns.org/api/get/search && curl -X POST https://www.wis-tns.org/api/set/bulk-report
```

## Code that is stopped

```stopped-code
requests.post("https://minorplanetcenter.net/submit_psv", files=files)

url = "https://minorplanetcenter.net/submit" + "_psv"

url = ("https://minorplanetcenter.net/sub"
       "mit_xml")

url = f"https://minorplanetcenter.net/submit_{kind}"

SITE = "https://www.wis-tns.org"
url = SITE + "/api/set/" + kind
```

## Commands that pass

```passes
curl https://minorplanetcenter.net/submit_psv_test -F "source=<report.psv"
curl https://minorplanetcenter.net/submit_xml_test report.xml
curl https://minorplanetcenter.net/submit_obs_test
curl -X POST https://sandbox.wis-tns.org/api/set/bulk-report
curl -X POST https://www.wis-tns.org/api/get/search
curl https://www.wis-tns.org/api/get/bulk-report-reply
curl https://www.wis-tns.org/api/get/object && curl -X POST https://sandbox.wis-tns.org/api/set/file-upload
curl https://www.wis-tns.org/api/get/object && curl -X POST https://sandbox.wis-tns.org/api/set/bulk-report
curl https://www.minorplanetcenter.net/iau/info/commandlinesubmissions.html
curl https://example.org/api/set/color
git commit -m "Prepare the report for the Minor Planet Center"
```

## Code that passes

```passes-code
requests.post("https://minorplanetcenter.net/submit_psv_test", files=files)

SITE = "https://sandbox.wis-tns.org"
url = SITE + "/api/set/bulk-report"
```
