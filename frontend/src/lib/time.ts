export function clock(n: number) {
  return [Math.floor(n / 60), n % 60]
    .map((i) => String(i).padStart(2, "0"))
    .join(":");
}
