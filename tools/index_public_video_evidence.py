"""Verify public contract-video evidence locally; no network or score/OCR inference. Run with python -I."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


def load(path):
    return json.loads(path.read_bytes())


def verify(path, metadata, root):
    with path.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    size = path.stat().st_size
    if digest != metadata['sha256'] or size != metadata.get('bytes', size):
        raise ValueError(f'hash or byte count mismatch: {path}')
    return {'path_from_runs': path.relative_to(root).as_posix(), 'sha256': digest, 'bytes': size}


def collect(archive, current):
    root = current.parent
    cst = timezone(timedelta(hours=8))
    index = {'schema': 1, 'path_base': 'runs/', 'owner_uid': 23415510,
             'scope': 'archived view records from the two runs; not a full account search',
             'layer_note': 'media and PNG verification below covers this run only, not earlier Dimo downloads',
             'collection': {}, 'submissions': []}
    frames_count = 0
    for vf in sorted([*archive.glob('bilibili-view-*/response.json'), *current.glob('video-view-*/view.json')]):
        manifest = load(vf.parent/'manifest.json')
        md = manifest.get('sources', [manifest])[0]
        view = verify(vf, md, root)
        view['url'] = md.get('source_url') or md['url']
        doc = load(vf); d = doc['data']; b = d['bvid']; pages = d['pages']
        if (doc['code'] != 0 or d['owner']['mid'] != index['owner_uid'] or
                parse_qs(urlsplit(view['url']).query)['bvid'] != [b]):
            raise ValueError(f'wrong view identity: {b}')
        record = {'url': f'https://www.bilibili.com/video/{b}/', 'bvid': b, 'aid': d['aid'],
                  'owner': {k:d['owner'][k] for k in ('mid','name')}, 'title':d['title'],
                  'pub_time_utc8': datetime.fromtimestamp(d['pubdate'], cst).isoformat(), 'pages': [
                      {k:p[k] for k in ('page','part','cid','duration')} for p in pages], 'view_response':view}
        if b == 'BV12SKp6fEph':
            s = d['ugc_season']; episodes = [e for sec in s['sections'] for e in sec['episodes']]
            if s['mid'] != index['owner_uid'] or len(episodes) != s['ep_count']:
                raise ValueError('collection count/owner changed')
            index['collection'] = {'source_view_bvid':b, 'id':s['id'],'title':s['title'],'mid':s['mid'],
                                   'ep_count':s['ep_count'], 'episodes':[
                                       {k:e[k] for k in ('bvid','cid','title')} for e in episodes]}
        pf = current/f'video-play-{b}'/'play.json'
        if pf.exists():
            pm = load(pf.parent/'manifest.json'); play = verify(pf, pm, root)
            url = pm['source_url']; query = parse_qs(urlsplit(url).query)
            if query['bvid'] != [b] or query['cid'] != [str(pages[0]['cid'])] or pages[0]['page'] != 1:
                raise ValueError('wrong play BV or part')
            pd = load(pf); stream = pd['data']; segments = stream['durl']
            if pd['code'] != 0 or len(segments) != 1: raise ValueError('unexpected play response')
            play.update(url=url, quality=stream['quality'],page=1,cid=pages[0]['cid']); record['play_response'] = play
            video = current/f'video-media-{b}'/'video.mp4'; mm=load(video.parent/'manifest.json')
            if segments[0]['url'] != mm['source_url'] or segments[0]['size'] != mm['bytes']:
                raise ValueError('media does not match reported source or size')
            record['media'] = verify(video, mm, root)
            fd = current/f'video-frames-{b}'; fm = load(fd/'manifest.json')
            if fm['status'] != 'complete' or fm['sha256'] != record['media']['sha256']:
                raise ValueError('incomplete frame extraction or mismatched input')
            frames = [{**verify(fd/x['file'], x, root), **{k:x[k] for k in (
                'pts','time_base','requested_seconds','actual_seconds')}} for x in fm['frames']]
            record['decoded']={'width':fm['width'],'height':fm['height'],'rule':fm['selection_rule'],'frames':frames}
            frames_count += len(frames)
        index['submissions'].append(record)
    if not index['collection'] or len({r['bvid'] for r in index['submissions']}) != len(index['submissions']):
        raise ValueError('missing collection or conflicting view records')
    index['verified_totals']={'view_responses':len(index['submissions']),
                              'play_media_pairs':sum('media' in r for r in index['submissions']),
                              'decoded_pngs':frames_count}
    return index


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True); p.add_argument('--current',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(); index=collect(args.archive.resolve(),args.current.resolve())
    with args.out.open('x',encoding='utf-8') as f: json.dump(index,f,indent=2,ensure_ascii=False); f.write('\n')
    print(index['verified_totals'])
