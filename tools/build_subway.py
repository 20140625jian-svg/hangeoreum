"""수도권 지하철·전철 노선 자료 만들기 (OpenStreetMap → subway.json)

OpenStreetMap 의 노선(route=subway/light_rail/train) 정보에서
'노선 이름 · 방향 · 역 순서 · 역 위치'만 뽑아 작게 저장합니다. 앱은 이 파일로 지하철 경로를 찾아요.

사용법:
  1) Overpass 에서 받은 원본 JSON 을 준비 (README 참고)
  2) python3 tools/build_subway.py 원본.json subway.json
자료 출처: © OpenStreetMap contributors (ODbL)
"""
import json
import re
import sys

STOP_ROLES = ("stop", "stop_entry_only", "stop_exit_only")


def clean(name):
    name = re.sub(r"\(.*?\)", "", name or "").strip()
    return re.sub(r"역$", "", name).strip()


def main(src, dst):
    raw = json.load(open(src, encoding="utf-8"))
    nodes = {e["id"]: e for e in raw["elements"] if e["type"] == "node"}
    lines = []
    for r in raw["elements"]:
        if r["type"] != "relation":
            continue
        t = r.get("tags", {})
        mem = [m for m in r.get("members", []) if m["type"] == "node" and m.get("role") in STOP_ROLES]
        if len(mem) < 3:   # 정차 정보가 없으면 승강장(platform)으로
            mem = [m for m in r.get("members", []) if m["type"] == "node" and (m.get("role") or "").startswith("platform")]
        stops = []
        for m in mem:
            n = nodes.get(m["ref"])
            if not n:
                continue
            nm = clean(n.get("tags", {}).get("name:ko") or n.get("tags", {}).get("name"))
            if not nm or (stops and stops[-1][0] == nm):
                continue
            stops.append([nm, round(n["lat"], 5), round(n["lon"], 5)])
        if len(stops) < 3:
            continue
        name = t.get("name:ko") or t.get("name") or t.get("ref") or "노선"
        line = re.split(r"[:：]", name)[0].strip()
        if re.search(r"KTX|ITX|무궁화|새마을|SRT|직통열차", line):   # 장거리·특급 열차는 빼기
            continue
        lines.append({
            "n": line,
            "c": t.get("colour", ""),
            "f": clean(t.get("from")) or stops[0][0],
            "t": clean(t.get("to")) or stops[-1][0],
            "s": stops,
        })
    # 같은 노선·같은 방향·같은 역 순서는 하나만
    seen, out = set(), []
    for l in lines:
        key = (l["n"], tuple(s[0] for s in l["s"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(l)
    json.dump({"source": "© OpenStreetMap contributors (ODbL)", "lines": out}, open(dst, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    names = sorted({l["n"] for l in out})
    print(f"노선(방향별) {len(out)}개 · 노선 이름 {len(names)}개")
    print(", ".join(names[:60]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
