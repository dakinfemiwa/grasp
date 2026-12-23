"use client";

import { useEffect, useState } from "react";

import { describeApiError, type Overview, topicsApi } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

export function useOverview() {
  const withToken = useWithToken();
  const [overview, setOverview] = useState<Overview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    withToken(topicsApi.overview)
      .then((o) => !cancelled && setOverview(o))
      .catch((e) => !cancelled && setError(describeApiError(e)));
    return () => {
      cancelled = true;
    };
  }, [withToken, attempt]);

  function retry() {
    setError(null);
    setAttempt((n) => n + 1);
  }

  return { overview, error, retry };
}
