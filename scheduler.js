/*
 * 单 CPU 离散时间调度模拟器
 * 支持 FCFS、非抢占 SJF、RR。
 *
 * 统一事件规则：
 * 1. 进程只在到达时刻进入就绪队列；所有时刻均为整数。
 * 2. FCFS：到达时间早者先运行；到达时间相同按输入顺序。
 * 3. SJF ：执行时间短者先运行；执行时间相同按到达时间，仍相同按输入顺序。
 * 4. RR  ：时间片到期时，先接纳此刻新到达的进程，再把当前进程放回队尾。
 *          若当前进程恰在此时完成，则不再放回队列。
 * 5. 非抢占算法不会因新进程到达而中断当前进程。
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.Scheduler = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const ALGORITHMS = ["FCFS", "SJF", "RR"];
  const ALGORITHM_LABELS = {
    FCFS: "FCFS（先来先服务）",
    SJF: "SJF（非抢占短作业优先）",
    RR: "RR（时间片轮转）",
  };

  function normalizeAlgorithm(algorithm) {
    const value = String(algorithm || "").toUpperCase();
    if (!ALGORITHMS.includes(value)) {
      throw new Error("不支持的调度算法：" + algorithm);
    }
    return value;
  }

  function validateProcesses(processes, options) {
    const opts = options || {};
    const min = opts.min === undefined ? 3 : opts.min;
    const max = opts.max === undefined ? 6 : opts.max;

    if (!Array.isArray(processes)) {
      throw new Error("进程表必须是数组");
    }
    if (processes.length < min || processes.length > max) {
      throw new Error("进程数必须在 " + min + " 到 " + max + " 之间");
    }

    const seen = new Set();
    return processes.map(function (p, index) {
      const id = String(p && p.id !== undefined && p.id !== null ? p.id : "").trim();
      if (!id) {
        throw new Error("第 " + (index + 1) + " 个进程缺少进程名");
      }
      if (seen.has(id)) {
        throw new Error("进程名重复：" + id);
      }
      seen.add(id);

      const arrival = Number(p.arrival);
      const burst = Number(p.burst);
      if (!Number.isInteger(arrival) || arrival < 0) {
        throw new Error("进程 " + id + " 的到达时间必须是非负整数");
      }
      if (!Number.isInteger(burst) || burst <= 0) {
        throw new Error("进程 " + id + " 的执行时间必须是正整数");
      }
      if (arrival > 100000 || burst > 10000) {
        throw new Error("进程 " + id + " 的时间参数过大");
      }
      return { id: id, arrival: arrival, burst: burst, order: index };
    });
  }

  function validateQuantum(quantum) {
    const q = Number(quantum);
    if (!Number.isInteger(q) || q <= 0) {
      throw new Error("RR 时间片必须是正整数");
    }
    return q;
  }

  function cloneStates(validated) {
    return validated.map(function (p) {
      return {
        id: p.id,
        arrival: p.arrival,
        burst: p.burst,
        order: p.order,
        remaining: p.burst,
        firstStart: null,
        completion: null,
      };
    });
  }

  function finishMetrics(state) {
    state.response = state.firstStart - state.arrival;
    state.turnaround = state.completion - state.arrival;
    state.waiting = state.turnaround - state.burst;
  }

  function pushIdle(segments, start, end) {
    if (end > start) {
      segments.push({ pid: null, start: start, end: end, idle: true });
    }
  }

  function runNonPreemptive(states, algorithm, segments) {
    const arrivals = states.slice().sort(function (a, b) {
      return a.arrival - b.arrival || a.order - b.order;
    });
    let nextArrival = 0;
    let clock = 0;
    let completed = 0;
    const ready = [];

    while (completed < states.length) {
      while (nextArrival < arrivals.length && arrivals[nextArrival].arrival <= clock) {
        ready.push(arrivals[nextArrival]);
        nextArrival += 1;
      }

      if (ready.length === 0) {
        if (nextArrival < arrivals.length) {
          const nextTime = arrivals[nextArrival].arrival;
          pushIdle(segments, clock, nextTime);
          clock = nextTime;
          continue;
        }
        break;
      }

      let picked = 0;
      for (let i = 1; i < ready.length; i += 1) {
        let better;
        if (algorithm === "FCFS") {
          better =
            ready[i].arrival < ready[picked].arrival ||
            (ready[i].arrival === ready[picked].arrival && ready[i].order < ready[picked].order);
        } else {
          better =
            ready[i].burst < ready[picked].burst ||
            (ready[i].burst === ready[picked].burst && ready[i].arrival < ready[picked].arrival) ||
            (ready[i].burst === ready[picked].burst &&
              ready[i].arrival === ready[picked].arrival &&
              ready[i].order < ready[picked].order);
        }
        if (better) {
          picked = i;
        }
      }

      const current = ready.splice(picked, 1)[0];
      if (current.firstStart === null) {
        current.firstStart = clock;
      }
      clock += current.burst;
      current.remaining = 0;
      current.completion = clock;
      segments.push({ pid: current.id, start: current.completion - current.burst, end: current.completion, idle: false });
      finishMetrics(current);
      completed += 1;
    }
  }

  function runRoundRobin(states, quantum, segments) {
    const arrivals = states.slice().sort(function (a, b) {
      return a.arrival - b.arrival || a.order - b.order;
    });
    let nextArrival = 0;
    let clock = 0;
    let completed = 0;
    let current = null;
    let quantumLeft = quantum;
    const ready = [];

    while (completed < states.length) {
      while (nextArrival < arrivals.length && arrivals[nextArrival].arrival <= clock) {
        ready.push(arrivals[nextArrival]);
        nextArrival += 1;
      }

      if (current === null) {
        if (ready.length > 0) {
          current = ready.shift();
          quantumLeft = quantum;
        } else if (nextArrival < arrivals.length) {
          const nextTime = arrivals[nextArrival].arrival;
          pushIdle(segments, clock, nextTime);
          clock = nextTime;
          continue;
        } else {
          break;
        }
      }

      const run = Math.min(quantumLeft, current.remaining);
      if (current.firstStart === null) {
        current.firstStart = clock;
      }
      segments.push({ pid: current.id, start: clock, end: clock + run, idle: false });
      clock += run;
      current.remaining -= run;
      quantumLeft -= run;

      if (current.remaining === 0) {
        current.completion = clock;
        finishMetrics(current);
        completed += 1;
        current = null;
      } else {
        if (quantumLeft !== 0) {
          throw new Error("RR 模拟状态异常：时间片未到期但进程未完成");
        }
        // 关键规则：同刻到达的新进程先入队，再把时间片到期的当前进程放回队尾。
        while (nextArrival < arrivals.length && arrivals[nextArrival].arrival <= clock) {
          ready.push(arrivals[nextArrival]);
          nextArrival += 1;
        }
        ready.push(current);
        current = null;
        quantumLeft = quantum;
      }
    }
  }

  function sumBy(list, getter) {
    return list.reduce(function (total, item) {
      return total + getter(item);
    }, 0);
  }

  function average(list, getter) {
    return list.length ? sumBy(list, getter) / list.length : 0;
  }

  function summarize(states, segments) {
    const last = segments.length ? segments[segments.length - 1].end : 0;
    const busyTime = sumBy(states, function (p) {
      return p.burst;
    });
    const idleTime = Math.max(0, last - busyTime);
    return {
      processCount: states.length,
      totalTime: last,
      busyTime: busyTime,
      idleTime: idleTime,
      cpuUtilization: last > 0 ? busyTime / last : 0,
      dispatchCount: segments.filter(function (s) {
        return !s.idle;
      }).length,
      averageWaiting: average(states, function (p) {
        return p.waiting;
      }),
      maxWaiting: states.length
        ? Math.max.apply(
            null,
            states.map(function (p) {
              return p.waiting;
            })
          )
        : 0,
      averageResponse: average(states, function (p) {
        return p.response;
      }),
      averageTurnaround: average(states, function (p) {
        return p.turnaround;
      }),
      averageCompletion: average(states, function (p) {
        return p.completion;
      }),
    };
  }

  function simulate(processes, algorithm, quantum, options) {
    const selectedAlgorithm = normalizeAlgorithm(algorithm);
    const validated = validateProcesses(processes, options);
    const states = cloneStates(validated);
    const segments = [];
    const selectedQuantum = selectedAlgorithm === "RR" ? validateQuantum(quantum) : null;

    if (selectedAlgorithm === "RR") {
      runRoundRobin(states, selectedQuantum, segments);
    } else {
      runNonPreemptive(states, selectedAlgorithm, segments);
    }

    const processRows = states
      .slice()
      .sort(function (a, b) {
        return a.order - b.order;
      })
      .map(function (p, index) {
        return {
          index: index + 1,
          id: p.id,
          arrival: p.arrival,
          burst: p.burst,
          firstStart: p.firstStart,
          completion: p.completion,
          response: p.response,
          turnaround: p.turnaround,
          waiting: p.waiting,
        };
      });

    return {
      algorithm: selectedAlgorithm,
      quantum: selectedQuantum,
      processes: processRows,
      segments: segments,
      summary: summarize(states, segments),
    };
  }

  function metricsTable(result) {
    return result.processes.map(function (p) {
      return {
        进程: p.id,
        到达时间: p.arrival,
        执行时间: p.burst,
        首次运行: p.firstStart,
        完成时间: p.completion,
        响应时间: p.response,
        周转时间: p.turnaround,
        等待时间: p.waiting,
      };
    });
  }

  return {
    ALGORITHMS: ALGORITHMS,
    ALGORITHM_LABELS: ALGORITHM_LABELS,
    validateProcesses: validateProcesses,
    validateQuantum: validateQuantum,
    simulate: simulate,
    metricsTable: metricsTable,
  };
});
