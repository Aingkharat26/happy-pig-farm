"""Download original Roblox image assets for the UI alpha-bleed fix [UIAlphaBleed 2026-12-19].

The download URLs come from Studio MCP `open_cloud_invoke` calls to
GET /asset-delivery-api/v1/assetId/<id> (scope legacy-asset:manage). Their
answers ("assetId/<id> -> 200 OK ... "location":"https://fts.rbxcdn.com/...")
are pulled from a Claude Code session transcript (.jsonl) or any text file.
The CDN link is requested with Accept-Encoding: identity and without the
`encoding=zstd` query, which returns the plain PNG.

usage: python tools/fetch_roblox_image_originals.py <transcript_or_text> <out_dir>
"""
import gzip
import os
import re
import sys
import urllib.request

PAT = re.compile(
    r'assetId/(\d+) -> 200 OK\\n\\n\{\\"location\\":\\"(https://fts\.rbxcdn\.com/[^"\\]+)'
    r'|assetId/(\d+) -> 200 OK\s+\{"location":"(https://fts\.rbxcdn\.com/[^"]+)'
)


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    text = open(src, encoding="utf-8", errors="replace").read()
    found = {}
    for m in PAT.finditer(text):
        aid = m.group(1) or m.group(3)
        url = m.group(2) or m.group(4)
        found[aid] = url.replace("\\u0026", "&")
    got = skipped = failed = 0
    for aid, url in sorted(found.items()):
        dst = os.path.join(out, f"{aid}.png")
        if os.path.exists(dst) and os.path.getsize(dst) > 0:
            skipped += 1
            continue
        url = url.replace("encoding=zstd&", "")
        req = urllib.request.Request(url, headers={"Accept-Encoding": "identity"})
        try:
            data = urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:  # noqa: BLE001
            print("FAIL", aid, e)
            failed += 1
            continue
        if data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            print("NOTPNG", aid, data[:8])
        open(dst, "wb").write(data)
        got += 1
    print(f"urls={len(found)} downloaded={got} cached={skipped} failed={failed}")


if __name__ == "__main__":
    main()
