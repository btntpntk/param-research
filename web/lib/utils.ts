import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Concatenate class names with proper Tailwind conflict resolution.
 *
 * Without twMerge, passing both `max-w-lg` (from a primitive's default) and
 * `max-w-6xl` (from a consumer override) leaves both classes on the element.
 * Tailwind's CSS output order — not the order classes were passed — decides
 * which wins, which is rarely what the caller intended. twMerge dedupes
 * conflicting Tailwind utilities so the last-passed value always wins.
 */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}
