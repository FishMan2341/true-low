"""Polite, resumable download of estimate packages. One connection, at most 2 requests a second, about 1.5 MB/s."""
import hashlib
import json
import pathlib
import time

import requests

BASE = "https://ftp.dot.state.tx.us/pub/txdot-info/cmd/cserve/distinfo/cisrpts/"


def fetch(jobs, out, turn=None, tries=9):
    """turn: optional object with tick(nbytes), used to share the network with other jobs."""
    import truststore
    truststore.inject_into_ssl()
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    man = out / "manifest.json"; M = json.loads(man.read_text()) if man.exists() else {}
    s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (research script)"
    for i, j in enumerate(jobs):
        p = out / f"{j}.pdf"
        if p.exists() or M.get(j, {}).get("status") == 404:
            continue
        n = 0
        for k in range(tries):
            try:
                r = s.get(BASE + j + ".pdf", timeout=60)
                if r.status_code == 404:
                    M[j] = dict(status=404); break
                if r.status_code == 200 and r.content[:4] == b"%PDF":
                    t = p.with_suffix(".part"); t.write_bytes(r.content); t.replace(p); n = len(r.content)
                    M[j] = dict(status=200, bytes=n, sha256=hashlib.sha256(r.content).hexdigest(), modified=r.headers.get("Last-Modified"))
                    break
            except requests.RequestException:
                pass
            time.sleep(min(120, 3 * 2 ** k))
        else:
            M[j] = dict(status="failed")
        if i % 25 == 0:
            man.write_text(json.dumps(M))
        turn.tick(n) if turn else time.sleep(max(.5, n / 1.5e6))
    man.write_text(json.dumps(M))
    return M
