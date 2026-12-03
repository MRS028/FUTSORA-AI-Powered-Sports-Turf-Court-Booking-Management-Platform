import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

// joins class names and lets the last Tailwind class win ("p-2 p-4" -> "p-4")
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
