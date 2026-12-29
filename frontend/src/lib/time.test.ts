import { expect, test } from "vitest";
import { clock } from "./time";
test("clock", () => {
  expect([120, 90, 9, 0].map(clock)).toEqual([
    "02:00",
    "01:30",
    "00:09",
    "00:00",
  ]);
});
