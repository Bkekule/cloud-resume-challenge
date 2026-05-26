import { EyeIcon } from "@phosphor-icons/react";

interface ViewCounterProps {
  viewCount: number | null;
}

export default function ViewCounter({ viewCount }: ViewCounterProps) {
  return (
    <div className="view-counter">
      <span className="view-logo">
        <EyeIcon size={24} />
      </span>
      <span className="view-count">{viewCount ?? "—"}</span>
    </div>
  );
}
