#!/usr/bin/env node
/* 无第三方依赖的验证脚本：交叉核对 + 规则边界测试 + 指标取舍反例。 */
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const Scheduler = require(path.join(root, "scheduler.js"));
const casesData = JSON.parse(fs.readFileSync(path.join(root, "data", "cases.json"), "utf8"));
const referenceData = JSON.parse(
  fs.readFileSync(path.join(root, "data", "reference-results.json"), "utf8")
);

let checks = 0;

function near(actual, expected, message) {
  const diff = Math.abs(Number(actual) - Number(expected));
  assert.ok(diff <= 1e-9, `${message}: expected ${expected}, got ${actual}`);
  checks += 1;
}

function compareResult(actual, expected, label) {
  assert.equal(actual.algorithm, expected.algorithm, `${label}: algorithm`);
  assert.equal(actual.quantum, expected.quantum, `${label}: quantum`);
  assert.equal(actual.processes.length, expected.processes.length, `${label}: process count`);
  for (let i = 0; i < expected.processes.length; i += 1) {
    const a = actual.processes[i];
    const e = expected.processes[i];
    for (const key of [
      "index",
      "id",
      "arrival",
      "burst",
      "firstStart",
      "completion",
      "response",
      "turnaround",
      "waiting",
    ]) {
      assert.equal(a[key], e[key], `${label}: process ${e.id} ${key}`);
      checks += 1;
    }
  }
  assert.equal(actual.segments.length, expected.segments.length, `${label}: segment count`);
  for (let i = 0; i < expected.segments.length; i += 1) {
    assert.deepEqual(actual.segments[i], expected.segments[i], `${label}: segment ${i}`);
    checks += 1;
  }
  for (const key of [
    "processCount",
    "totalTime",
    "busyTime",
    "idleTime",
    "dispatchCount",
  ]) {
    assert.equal(actual.summary[key], expected.summary[key], `${label}: summary ${key}`);
    checks += 1;
  }
  for (const key of [
    "cpuUtilization",
    "averageWaiting",
    "maxWaiting",
    "averageResponse",
    "averageTurnaround",
    "averageCompletion",
  ]) {
    near(actual.summary[key], expected.summary[key], `${label}: summary ${key}`);
  }
}

function assertSegments(result, expected, label) {
  const actual = result.segments.map((s) => (s.idle ? "IDLE" : s.pid));
  assert.deepEqual(actual, expected, `${label}: segments ${actual.join(" ")}`);
  checks += 1;
}

// 1. 全部内置案例与独立 Python 参考实现逐项核对
assert.equal(referenceData.results.length > 0, true, "reference results must exist");
for (const item of referenceData.results) {
  const testCase = casesData.cases.find((c) => c.id === item.caseId);
  assert.ok(testCase, `missing case ${item.caseId}`);
  const actual = Scheduler.simulate(
    testCase.processes,
    item.algorithm,
    item.quantum === null ? undefined : item.quantum
  );
  compareResult(actual, item.result, `${item.caseId}/${item.algorithm}/${item.quantum}`);
}

// 2. FCFS：到达时间相同，按输入顺序
{
  const result = Scheduler.simulate(
    [
      { id: "A", arrival: 0, burst: 2 },
      { id: "B", arrival: 0, burst: 2 },
      { id: "C", arrival: 0, burst: 2 },
    ],
    "FCFS"
  );
  assertSegments(result, ["A", "B", "C"], "FCFS tie by input order");
}

// 3. SJF：执行时间相同，按到达时间；同时到达再按输入顺序
{
  const result = Scheduler.simulate(
    [
      { id: "A", arrival: 0, burst: 5 },
      { id: "B", arrival: 0, burst: 5 },
      { id: "C", arrival: 0, burst: 2 },
      { id: "D", arrival: 1, burst: 5 },
    ],
    "SJF"
  );
  assertSegments(result, ["C", "A", "B", "D"], "SJF tie by arrival then input order");
}

// 4. RR：时间片到期与新进程到达同刻，新进程先入队
{
  const result = Scheduler.simulate(
    [
      { id: "P1", arrival: 0, burst: 4 },
      { id: "P2", arrival: 2, burst: 1 },
    ],
    "RR",
    2,
    { min: 2, max: 2 }
  );
  assertSegments(result, ["P1", "P2", "P1"], "RR new arrival before expired process");
  assert.deepEqual(
    result.segments.map((s) => [s.start, s.end]),
    [
      [0, 2],
      [2, 3],
      [3, 5],
    ]
  );
  checks += 1;
}

// 5. RR：当前进程恰在时间片边界完成时不再入队
{
  const result = Scheduler.simulate(
    [
      { id: "P1", arrival: 0, burst: 2 },
      { id: "P2", arrival: 0, burst: 4 },
    ],
    "RR",
    2,
    { min: 2, max: 2 }
  );
  assertSegments(result, ["P1", "P2", "P2"], "RR completion at quantum boundary");
  assert.equal(result.processes[0].completion, 2, "P1 completion");
  checks += 1;
}

// 6. CPU 空闲区间
{
  const result = Scheduler.simulate(
    [
      { id: "P1", arrival: 3, burst: 2 },
      { id: "P2", arrival: 5, burst: 1 },
      { id: "P3", arrival: 6, burst: 1 },
    ],
    "FCFS"
  );
  assertSegments(result, ["IDLE", "P1", "P2", "P3"], "idle before first arrival");
  assert.deepEqual(
    result.segments[0],
    { pid: null, start: 0, end: 3, idle: true },
    "idle segment must span 0..3"
  );
  checks += 1;
}

// 7. 指标取舍反例：SJF 平均等待更低，但长进程 P1 的等待更差
{
  const tradeoff = casesData.cases.find((c) => c.id === "tradeoff");
  const fcfs = Scheduler.simulate(tradeoff.processes, "FCFS");
  const sjf = Scheduler.simulate(tradeoff.processes, "SJF");
  const fcfsP1 = fcfs.processes.find((p) => p.id === "P1");
  const sjfP1 = sjf.processes.find((p) => p.id === "P1");
  assert.equal(fcfsP1.waiting, 0);
  assert.equal(sjfP1.waiting, 3);
  assert.ok(sjf.summary.averageWaiting < fcfs.summary.averageWaiting);
  assert.ok(sjfP1.waiting > fcfsP1.waiting);
  checks += 4;
}

// 8. 输入校验
{
  assert.throws(
    () => Scheduler.simulate([{ id: "P1", arrival: 0, burst: 2 }], "FCFS"),
    /进程数/
  );
  assert.throws(
    () =>
      Scheduler.simulate(
        [
          { id: "P1", arrival: 0, burst: 2 },
          { id: "P1", arrival: 0, burst: 2 },
          { id: "P3", arrival: 0, burst: 2 },
        ],
        "FCFS"
      ),
    /进程名重复/
  );
  assert.throws(
    () =>
      Scheduler.simulate(
        [
          { id: "P1", arrival: -1, burst: 2 },
          { id: "P2", arrival: 0, burst: 2 },
          { id: "P3", arrival: 0, burst: 2 },
        ],
        "FCFS"
      ),
    /到达时间/
  );
  assert.throws(
    () =>
      Scheduler.simulate(
        [
          { id: "P1", arrival: 0, burst: 2 },
          { id: "P2", arrival: 0, burst: 2 },
          { id: "P3", arrival: 0, burst: 2 },
        ],
        "RR",
        0
      ),
    /时间片/
  );
  checks += 4;
}

// 9. 不变量：服务时间之和 = busyTime；总时间 = busyTime + idleTime
for (const testCase of casesData.cases) {
  for (const algorithm of ["FCFS", "SJF", "RR"]) {
    const quanta = algorithm === "RR" ? testCase.rrQuanta : [undefined];
    for (const quantum of quanta) {
      const result = Scheduler.simulate(testCase.processes, algorithm, quantum);
      const totalBurst = testCase.processes.reduce((sum, p) => sum + p.burst, 0);
      assert.equal(result.summary.busyTime, totalBurst, `${testCase.id} busyTime invariant`);
      assert.equal(
        result.summary.totalTime,
        result.summary.busyTime + result.summary.idleTime,
        `${testCase.id} time invariant`
      );
      checks += 2;
    }
  }
}

console.log(`All checks passed: ${checks} assertions across ${casesData.cases.length} cases.`);
