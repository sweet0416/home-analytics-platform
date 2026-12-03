export function returnPath(value: unknown): string {
  if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//') || /[\\\s]/.test(value)) return '/';
  // Use a fixed base to normalize dot segments. Only the resulting local path is returned.
  const target = new URL(value, 'https://hap.invalid');
  if (target.pathname.startsWith('//') || /^\/(login|session-unavailable)\/?$/i.test(target.pathname)) return '/';
  return target.pathname + target.search + target.hash;
}
