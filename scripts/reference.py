#!/usr/bin/env python3
"""独立 Python 参考实现：用于与浏览器/Node 调度内核交叉核对。

用法：
    python scripts/reference.py --cases data/cases.json --output data/reference-results.json

本文件不依赖项目内的 JavaScript 代码，只遵循 docs/实验报告.md 中写明的规则。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def validate_processes(processes, min_count=3, max_count=6):
    if not isinstance(processes, list):
        raise ValueError("processes must be a list")
    if not min_count <= len(processes) <= max_count:
        raise ValueError(f"process count must be in [{min_count}, {max_count}]")
    seen = set()
    normalized = []
    for order, p in enumerate(processes):
        pid = str(p.get("id", "")).strip()
        if not pid:
            raise ValueError("process id is required")
        if pid in seen:
            raise ValueError(f"duplicate process id: {pid}")
        seen.add(pid)
        arrival = p.get("arrival")
        burst = p.get("burst")
        if not isinstance(arrival, int) or isinstance(arrival, bool) or arrival < 0:
            raise ValueError(f"{pid}: arrival must be a non-negative integer")
        if not isinstance(burst, int) or isinstance(burst, bool) or burst <= 0:
            raise ValueError(f"{pid}: burst must be a positive integer")
        normalized.append(
            {
                "id": pid,
                "arrival": arrival,
                "burst": burst,
                "order": order,
                "remaining": burst,
                "firstStart": None,
                "completion": None,
            }
        )
    return normalized


def finish_metrics(state):
    state["response"] = state["firstStart"] - state["arrival"]
    state["turnaround"] = state["completion"] - state["arrival"]
    state["waiting"] = state["turnaround"] - state["burst"]


def add_idle(segments, start, end):
    if end > start:
        segments.append({"pid": None, "start": start, "end": end, "idle": True})


def run_non_preemptive(states, algorithm):
    arrivals = sorted(states, key=lambda p: (p["arrival"], p["order"]))
    ready = []
    segments = []
    next_arrival = 0
    clock = 0
    completed = 0

    while completed < len(states):
        while next_arrival < len(arrivals) and arrivals[next_arrival]["arrival"] <= clock:
            ready.append(arrivals[next_arrival])
            next_arrival += 1

        if not ready:
            if next_arrival < len(arrivals):
                next_time = arrivals[next_arrival]["arrival"]
                add_idle(segments, clock, next_time)
                clock = next_time
                continue
            break

        if algorithm == "FCFS":
            key = lambda p: (p["arrival"], p["order"])
        elif algorithm == "SJF":
            key = lambda p: (p["burst"], p["arrival"], p["order"])
        else:
            raise ValueError(f"unsupported non-preemptive algorithm: {algorithm}")
        current = min(ready, key=key)
        ready.remove(current)

        current["firstStart"] = clock
        start = clock
        clock += current["burst"]
        current["remaining"] = 0
        current["completion"] = clock
        segments.append({"pid": current["id"], "start": start, "end": clock, "idle": False})
        finish_metrics(current)
        completed += 1

    return segments


def run_round_robin(states, quantum):
    arrivals = sorted(states, key=lambda p: (p["arrival"], p["order"]))
    ready = []
    segments = []
    next_arrival = 0
    clock = 0
    completed = 0
    current = None
    quantum_left = quantum

    while completed < len(states):
        while next_arrival < len(arrivals) and arrivals[next_arrival]["arrival"] <= clock:
            ready.append(arrivals[next_arrival])
            next_arrival += 1

        if current is None:
            if ready:
                current = ready.pop(0)
                quantum_left = quantum
            elif next_arrival < len(arrivals):
                next_time = arrivals[next_arrival]["arrival"]
                add_idle(segments, clock, next_time)
                clock = next_time
                continue
            else:
                break

        run = min(quantum_left, current["remaining"])
        if current["firstStart"] is None:
            current["firstStart"] = clock
        segments.append({"pid": current["id"], "start": clock, "end": clock + run, "idle": False})
        clock += run
        current["remaining"] -= run
        quantum_left -= run

        if current["remaining"] == 0:
            current["completion"] = clock
            finish_metrics(current)
            completed += 1
            current = None
        else:
            if quantum_left != 0:
                raise RuntimeError("RR internal state error")
            # 同刻新到达先入队，再把时间片到期的当前进程放回队尾。
            while next_arrival < len(arrivals) and arrivals[next_arrival]["arrival"] <= clock:
                ready.append(arrivals[next_arrival])
                next_arrival += 1
            ready.append(current)
            current = None
            quantum_left = quantum

    return segments


def summarize(states, segments):
    last = segments[-1]["end"] if segments else 0
    busy = sum(p["burst"] for p in states)
    n = len(states)
    return {
        "processCount": n,
        "totalTime": last,
        "busyTime": busy,
        "idleTime": max(0, last - busy),
        "cpuUtilization": busy / last if last > 0 else 0,
        "dispatchCount": sum(1 for s in segments if not s["idle"]),
        "averageWaiting": sum(p["waiting"] for p in states) / n,
        "maxWaiting": max(p["waiting"] for p in states),
        "averageResponse": sum(p["response"] for p in states) / n,
        "averageTurnaround": sum(p["turnaround"] for p in states) / n,
        "averageCompletion": sum(p["completion"] for p in states) / n,
    }


def simulate(processes, algorithm, quantum=None):
    states = validate_processes(processes)
    if algorithm == "RR":
        if not isinstance(quantum, int) or isinstance(quantum, bool) or quantum <= 0:
            raise ValueError("RR quantum must be a positive integer")
        segments = run_round_robin(states, quantum)
        normalized_quantum = quantum
    elif algorithm in ("FCFS", "SJF"):
        segments = run_non_preemptive(states, algorithm)
        normalized_quantum = None
    else:
        raise ValueError(f"unsupported algorithm: {algorithm}")

    rows = []
    for index, p in enumerate(sorted(states, key=lambda x: x["order"]), start=1):
        rows.append(
            {
                "index": index,
                "id": p["id"],
                "arrival": p["arrival"],
                "burst": p["burst"],
                "firstStart": p["firstStart"],
                "completion": p["completion"],
                "response": p["response"],
                "turnaround": p["turnaround"],
                "waiting": p["waiting"],
            }
        )
    return {
        "algorithm": algorithm,
        "quantum": normalized_quantum,
        "processes": rows,
        "segments": segments,
        "summary": summarize(states, segments),
    }


def build_reference(cases_data):
    results = []
    for case in cases_data["cases"]:
        processes = case["processes"]
        for algorithm in ("FCFS", "SJF"):
            results.append(
                {
                    "caseId": case["id"],
                    "algorithm": algorithm,
                    "quantum": None,
                    "result": simulate(processes, algorithm),
                }
            )
        for quantum in case["rrQuanta"]:
            results.append(
                {
                    "caseId": case["id"],
                    "algorithm": "RR",
                    "quantum": quantum,
                    "result": simulate(processes, "RR", quantum),
                }
            )
    return {"version": 1, "generatedBy": "scripts/reference.py", "results": results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default="data/cases.json")
    parser.add_argument("--output", default="data/reference-results.json")
    args = parser.parse_args()

    cases_path = Path(args.cases)
    output_path = Path(args.output)
    cases_data = json.loads(cases_path.read_text(encoding="utf-8"))
    reference = build_reference(cases_data)
    output_path.write_text(
        json.dumps(reference, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(reference['results'])} reference results to {output_path}")


if __name__ == "__main__":
    main()
