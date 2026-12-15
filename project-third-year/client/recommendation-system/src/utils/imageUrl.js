/**
 * imageUrl.js — Routes TMDB images through wsrv.nl (Cloudflare-backed global CDN)
 * so posters, backdrops, and cast photos load in ~100ms instead of 6-7s on
 * throttled ISPs.
 */
export function tmdbImg(path, size = "w342") {
  if (!path) return "";
  const cleanPath = path.startsWith("/") ? path : `/${path}`;
  return `https://wsrv.nl/?url=https://image.tmdb.org/t/p/${size}${cleanPath}&output=webp`;
}
