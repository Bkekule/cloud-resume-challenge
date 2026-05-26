import { useState, useEffect } from "react";
import { incrementPageView } from "lib/viewCounterApi";

export function useViewCounter(pageId: string): number | null {
  const [viewCount, setViewCount] = useState<number | null>(null);
  useEffect(() => {
    // Guard against setting state after unmount — the cleanup sets this flag
    // so the resolved promise becomes a no-op if the component is gone.
    let cancelled = false;
    incrementPageView(pageId)
      .then((count) => { if (!cancelled) setViewCount(count); })
      .catch(() => { if (!cancelled) setViewCount(0); });
    return () => { cancelled = true; };
  }, [pageId]);
  return viewCount;
}
