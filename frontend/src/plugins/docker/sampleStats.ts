type Stats = Record<string, unknown>;

export async function sampleStats(
  ids: string[],
  serverLimit: number | undefined,
  read: (batch: string[]) => Promise<{ data: Stats[] }>,
  progress: (sampled: number) => void,
) {
  // Four workers per request. Avoid concurrent batches on slow hosts.
  const batchSize = Math.max(1, Math.min(8, Math.floor(serverLimit || 8)));
  const stats = new Map<string, Stats>();
  let failed = false;
  for (let start = 0; start < ids.length; start += batchSize) {
    const batch = ids.slice(start, start + batchSize);
    try {
      const result = await read(batch);
      for (const item of result.data) {
        const id = String(item.id);
        if (batch.includes(id)) stats.set(id, item);
      }
    } catch {
      failed = true;
    }
    progress(stats.size);
  }
  return { stats, failed };
}
