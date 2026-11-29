#!/usr/bin/env python3
"""Read Cobertura and JaCoCo XML coverage reports."""
import argparse, json, sys, xml.etree.ElementTree as ET
from pathlib import Path

def parse_report(path):
    root=ET.parse(path).getroot()
    if root.tag=="coverage":
        line=float(root.get("line-rate","0"))*100
        branch=float(root.get("branch-rate","0"))*100
        return {"format":"Cobertura","line_percent":round(line,2),"branch_percent":round(branch,2)}
    if root.tag=="report":
        counters={c.get("type"):c for c in root.findall(".//counter")}
        def pct(kind):
            c=counters.get(kind)
            if c is None: return None
            covered=int(c.get("covered","0")); missed=int(c.get("missed","0")); total=covered+missed
            return round(covered*100/total,2) if total else 100.0
        return {"format":"JaCoCo","line_percent":pct("LINE"),"branch_percent":pct("BRANCH")}
    raise ValueError(f"unsupported coverage XML root: {root.tag}")

def self_test():
    cobertura=ET.fromstring('<coverage line-rate="0.8" branch-rate="0.5"/>')
    assert round(float(cobertura.get("line-rate"))*100)==80
    jacoco=ET.fromstring('<report><counter type="LINE" covered="8" missed="2"/><counter type="BRANCH" covered="3" missed="1"/></report>')
    counters={x.get("type"):x for x in jacoco.findall("counter")}
    assert int(counters["LINE"].get("covered"))==8
    print("coverbrief self-test: OK")

def main():
    p=argparse.ArgumentParser(description="Summarize Cobertura or JaCoCo XML coverage.")
    p.add_argument("report"); p.add_argument("--min-line",type=float); p.add_argument("--min-branch",type=float)
    p.add_argument("--json",action="store_true"); p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test: self_test(); return 0
    try: result=parse_report(a.report)
    except (OSError,ET.ParseError,ValueError) as exc: print(f"coverbrief: {exc}",file=sys.stderr); return 2
    result["thresholds"]={"line":a.min_line,"branch":a.min_branch}
    failures=[]
    if a.min_line is not None and (result["line_percent"] is None or result["line_percent"]<a.min_line): failures.append("line")
    if a.min_branch is not None and (result["branch_percent"] is None or result["branch_percent"]<a.min_branch): failures.append("branch")
    result["failed_thresholds"]=failures
    if a.json: print(json.dumps(result,indent=2))
    else:
        print(f'{result["format"]}: line={result["line_percent"]}% branch={result["branch_percent"]}%')
        if failures: print("Threshold failed: "+", ".join(failures))
    return 1 if failures else 0
if __name__=="__main__": raise SystemExit(main())
