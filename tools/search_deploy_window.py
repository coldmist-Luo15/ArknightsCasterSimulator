"""Headless conditional deployment search. Reads scenario JSON, writes JSON to stdout."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.deploy_window import search_deployments

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('scenario',type=Path);p.add_argument('--details',action='store_true');a=p.parse_args()
    result=search_deployments(json.loads(a.scenario.read_bytes()))
    if not a.details:del result['details']
    print(json.dumps(result,ensure_ascii=False,indent=2))
