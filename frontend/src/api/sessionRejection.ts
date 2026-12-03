export async function isSessionRejection(status: number | undefined, data: unknown): Promise<boolean> {
  if (status !== 401) return false;
  // File downloads use responseType=blob, including for the middleware's JSON errors.
  if (data instanceof Blob && data.type.includes('application/json')) {
    try {
      data = JSON.parse(await data.text());
    } catch {
      return false;
    }
  }
  return typeof data === 'object' && data !== null && 'code' in data && data.code === 'UNAUTHORIZED';
}
