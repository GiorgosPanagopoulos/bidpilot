import { NO_DATA } from "./chartTheme";

export function NoData() {
  return (
    <div className="flex h-48 items-center justify-center rounded-lg border border-dashed border-line-strong text-sm text-muted">
      {NO_DATA}
    </div>
  );
}
