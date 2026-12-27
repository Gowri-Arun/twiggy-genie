import { SyntheticEvent } from "react";

export interface CuisineShortcut {
  id: string;
  label: string;
  query: string;
  image: string;
}

export const HERO_FOOD_IMAGE =
  "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1400&q=80";

export const CUISINE_SHORTCUTS: CuisineShortcut[] = [
  {
    id: "south-indian",
    label: "South Indian",
    query: "Recommend South Indian restaurants",
    image: "https://images.unsplash.com/photo-1630383249896-424e482df921?auto=format&fit=crop&w=400&q=80",
  },
  {
    id: "north-indian",
    label: "North Indian",
    query: "Recommend North Indian restaurants",
    image: "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=400&q=80",
  },
  {
    id: "chinese",
    label: "Chinese",
    query: "Recommend Chinese restaurants",
    image: "https://images.unsplash.com/photo-1585032226651-759b368d7246?auto=format&fit=crop&w=400&q=80",
  },
  {
    id: "biryani",
    label: "Biryani",
    query: "Recommend Biryani restaurants",
    image: "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=400&q=80",
  },
  {
    id: "pizza",
    label: "Pizza",
    query: "Recommend Pizza restaurants",
    image: "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=400&q=80",
  },
  {
    id: "desserts",
    label: "Desserts",
    query: "Recommend Desserts",
    image: "https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=400&q=80",
  },
  {
    id: "healthy",
    label: "Healthy",
    query: "Recommend Healthy restaurants",
    image: "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=400&q=80",
  },
];

const CUISINE_IMAGE_MAP: Record<string, string> = {
  "south indian": "https://images.unsplash.com/photo-1630383249896-424e482df921?auto=format&fit=crop&w=800&q=80",
  "north indian": "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80",
  "indian": "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80",
  "chinese": "https://images.unsplash.com/photo-1585032226651-759b368d7246?auto=format&fit=crop&w=800&q=80",
  "asian": "https://images.unsplash.com/photo-1585032226651-759b368d7246?auto=format&fit=crop&w=800&q=80",
  "biryani": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80",
  "pizza": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=800&q=80",
  "italian": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=800&q=80",
  "desserts": "https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=800&q=80",
  "dessert": "https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=800&q=80",
  "healthy": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=800&q=80",
  "salad": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=800&q=80",
  "fast food": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=800&q=80",
  "street food": "https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=800&q=80",
};

export const FALLBACK_FOOD_SVG =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="260" viewBox="0 0 400 260" fill="none"><rect width="400" height="260" fill="#FFF1E6"/><circle cx="200" cy="122" r="54" fill="#FFE0CC"/><path d="M174 122c0-14.36 11.64-26 26-26s26 11.64 26 26-11.64 26-26 26-26-11.64-26-26z" fill="#FC641D" fill-opacity="0.22"/><path d="M188 108v28m12-28v10a6 6 0 0 1-6 6v12m18-28v28" stroke="#FC641D" stroke-width="3" stroke-linecap="round"/></svg>`
  );

export function getCuisineImage(cuisine?: string | null): string {
  if (!cuisine) return HERO_FOOD_IMAGE;
  const normalized = cuisine.toLowerCase().trim();
  for (const [key, url] of Object.entries(CUISINE_IMAGE_MAP)) {
    if (normalized.includes(key)) return url;
  }
  return HERO_FOOD_IMAGE;
}

export function handleImageError(event: SyntheticEvent<HTMLImageElement>) {
  const img = event.currentTarget;
  if (img.dataset.fallbackApplied) return;
  img.dataset.fallbackApplied = "true";
  img.src = FALLBACK_FOOD_SVG;
}
