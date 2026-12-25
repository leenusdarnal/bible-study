export type ThemeMode = 'light' | 'dark';

export const THEME_STORAGE_KEY = 'bible-study:theme:v1';

export function isThemeMode(value: string | null): value is ThemeMode {
  return value === 'light' || value === 'dark';
}

export function resolveTheme(savedTheme: string | null, prefersDark: boolean): ThemeMode {
  if (isThemeMode(savedTheme)) return savedTheme;
  return prefersDark ? 'dark' : 'light';
}
