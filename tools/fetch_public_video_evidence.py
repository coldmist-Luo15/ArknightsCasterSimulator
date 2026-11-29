"""Archive public Bilibili view/play responses or one file named in an archived play response.

Run with python -I, from outside downloaded directories. Serial, no login/cookies,
no retries, no fallback for access restrictions. One newly created directory per download.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def get(path, url, name, bvid, *, expected_size=None, evidence_from=None, expect_json=False):
    path.mkdir(parents=True, exist_ok=False)
    ref = 'https://www.bilibili.com/video/' + bvid + '/'
    info = {'source_url': url, 'video_url': ref, 'bvid': bvid, 'method': 'GET',
            'request_time_utc': datetime.now(timezone.utc).isoformat(), 'parent_artifact': evidence_from}
    try:
        headers = {'User-Agent': 'Mozilla/5.0', 'Referer': ref}
        with urlopen(Request(url, headers=headers), timeout=45) as res:
            info.update(http_status=res.status, resolved_url=res.geturl(), content_type=res.headers.get_content_type())
            file = path / name
            digest = hashlib.sha256()
            size = 0
            with file.open('xb') as dst:
                while chunk := res.read(1024*1024):
                    size += len(chunk)
                    digest.update(chunk)
                    dst.write(chunk)
            info.update(file=name, sha256=digest.hexdigest(), bytes=size)
            if expected_size is not None and size != expected_size:
                raise ValueError('media size differs from play data')
            if expect_json:
                obj = json.loads(file.read_bytes())
                info['api_code'] = obj['code']
                if obj['code'] != 0:
                    raise ValueError(str(obj.get('message')))
                if 'owner' in obj['data'] and (obj['data']['owner']['mid'] != 23415510 or obj['data']['bvid'] != bvid):
                    raise ValueError('UID or BV mismatch')
            info['status'] = 'downloaded_not_viewed'
    except (HTTPError, URLError, ValueError, KeyError, TimeoutError, OSError) as e:
        info.update(status='stopped', error=str(e), http_status=getattr(e, 'code', info.get('http_status')))
        raise
    finally:
        (path/'manifest.json').write_text(json.dumps(info, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    print(bvid, info['bytes'], info['sha256'], flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['view','play','media']); p.add_argument('--out',type=Path,required=True)
    p.add_argument('--view-root',type=Path,help='earlier run containing bilibili-view folders')
    p.add_argument('bvids',nargs='+'); args=p.parse_args()
    for n,b in enumerate(args.bvids):
        if not re.fullmatch(r'BV[0-9A-Za-z]{10}',b): raise ValueError('invalid BV')
        if n: time.sleep(1.2)
        folder=args.out/f'video-{args.mode}-{b}'
        if args.mode=='view':
            get(folder, 'https://api.bilibili.com/x/web-interface/view?bvid='+b, 'view.json',b,expect_json=True)
        elif args.mode=='play':
            vf=args.out/f'video-view-{b}'/'view.json'
            if not vf.exists() and args.view_root: vf=args.view_root/f'bilibili-view-{b}'/'response.json'
            d=json.loads(vf.read_bytes())['data']; page=d['pages'][0]
            if d['bvid']!=b or d['owner']['mid']!=23415510 or page['page']!=1: raise ValueError('view identity mismatch')
            cid=page['cid']
            get(folder,f'https://api.bilibili.com/x/player/playurl?bvid={b}&cid={cid}&qn=16&fnval=0&fourk=0','play.json',b,expect_json=True,evidence_from=str(vf.resolve()))
        else:
            pf=args.out/f'video-play-{b}'/'play.json'; data=json.loads(pf.read_bytes())['data']; segments=data['durl']
            if len(segments)!=1: raise ValueError('not a single media segment')
            seg=segments[0]; url=seg['url']; loc=urlsplit(url)
            if loc.scheme!='https' or not loc.hostname or not any(loc.hostname.endswith(s) for s in ['.bilivideo.com','.bilivideo.cn']): raise ValueError('unexpected media origin')
            get(folder,url,'video.mp4',b,expected_size=seg['size'],evidence_from=str(pf.resolve()))


if __name__=='__main__': main()
