"use client";

import { useEffect, useState } from "react";
import { Icon } from "@/components/Icons";
import { REPO } from "@/lib/platform";

const API = "https://api.github.com/repos/mooosakhan/keyclick";
const CACHE_KEY = "keyclick-stars";

// Star count from the GitHub API, cached for the visit so we stay under its rate limit.
function useStars() {
  const [stars, setStars] = useState<number | null>(null);
  useEffect(() => {
    try {
      const cached = sessionStorage.getItem(CACHE_KEY);
      if (cached) return setStars(Number(cached));
    } catch {}
    fetch(API)
      .then(r => (r.ok ? r.json() : null))
      .then(d => {
        if (typeof d?.stargazers_count !== "number") return;
        setStars(d.stargazers_count);
        try { sessionStorage.setItem(CACHE_KEY, String(d.stargazers_count)); } catch {}
      })
      .catch(() => {});
  }, []);
  return stars;
}

export function StarButton() {
  const stars = useStars();
  return (
    <a className="btn btn-secondary btn-lg" href={REPO}>
      <Icon name="i-star" />Star on GitHub
      {stars !== null && <span className="star-count">{stars.toLocaleString()}</span>}
    </a>
  );
}
