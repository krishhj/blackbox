import { useState, useEffect, useRef } from "react";
import { motion, useReducedMotion } from "motion/react";
import { Shape } from "./Play";
import type { Row } from "../types";
import { sound } from "../lib/sound";
export function Machine({
  items = [],
  log = [],
  hero = false,
}: {
  items?: string[];
  log?: Row[];
  hero?: boolean;
}) {
  const reduced = useReducedMotion(),
    [shown, show] = useState(log.length),
    [digits, light] = useState("");
  const latest = log[shown],
    last = log[shown - 1],
    running = !!latest;
  const active = hero
    ? ["circle", "diamond"]
    : (latest?.inputs ?? (items.length ? items : (last?.inputs ?? [])));
  const output = running ? digits : items.length ? "" : last?.output;
  const stable = useRef(0);
  useEffect(() => {
    if (!latest) return;
    if (reduced) {
      show(log.length);
      sound("ping");
      return;
    }
    const start = performance.now();
    sound("hum");
    stable.current = window.setInterval(() => {
      const t = performance.now() - start;
      if (t >= 900 && !digits.length) {
        light(String(latest.output).slice(0, Math.floor((t - 900) / 85) + 1));
      }
      if (t > 1200) {
        sound("ping");
        light("");
        show((n) => n + 1);
        clearInterval(stable.current);
      }
    }, 32);
    return () => clearInterval(stable.current);
  }, [latest?.id, reduced]);
  return (
    <div className={"machine " + (running ? "running" : "")}>
      <i />
      <i />
      <i />
      <i />
      <div className="plate row justify-between">
        <span className="row">
          <b className="led" /> BB – 03
        </span>
        <span className="vents" />
        <span className="row">
          {[0, 1, 2, 3, 4].map((n) => (
            <b
              key={n}
              style={{ animationDelay: n * 0.14 + "s" }}
              className="led"
            />
          ))}
        </span>
      </div>
      <div className="slots">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            aria-label={i === 2 ? "Optional input" : "Input " + (i + 1)}
          >
            {active[i] ? (
              <motion.div
                key={(latest?.id ?? "") + active[i]}
                initial={reduced || hero ? false : { y: -24, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.17, delay: i * 0.06 }}
              >
                <Shape name={active[i]} />
              </motion.div>
            ) : i === 2 ? (
              "＋"
            ) : (
              "·"
            )}
          </span>
        ))}
        <b>=</b>
        <output>{output == null || output === "" ? "?" : output}</output>
      </div>
      <div className="labels">
        <span>IN 01</span>
        <span>IN 02</span>
        <span>OPT</span>
        <span />
        <span>OUTPUT</span>
      </div>
    </div>
  );
}
