export function Problem({ message }: { message: string }) {
  return <p className="problem" role="alert">{message}</p>;
}

export function Loading({ label = "Loading workspace…" }: { label?: string }) {
  return <p className="loading" role="status"><span />{label}</p>;
}

export function Score({ value }: { value: number | null | undefined }) {
  return <strong className="score">{value == null ? "—" : Number(value.toFixed(1))}</strong>;
}
