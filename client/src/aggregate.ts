import type { TimelogRow } from './types'

export interface Slice {
  name: string
  value: number
}

function parseHours(row: TimelogRow): number {
  const raw = (row['Hour(s)'] ?? '').trim()
  if (!raw) return 0
  const n = Number.parseFloat(raw)
  return Number.isFinite(n) ? n : 0
}

/**
 * Sum hours by column; group slices below `otherThreshold` fraction of total into "Other".
 */
export function aggregateBy(
  rows: TimelogRow[],
  column: 'Project Name' | 'Work Item',
  otherThreshold = 0.02,
): Slice[] {
  const totals = new Map<string, number>()
  for (const row of rows) {
    const label = (row[column] ?? '').trim() || '(empty)'
    const h = parseHours(row)
    totals.set(label, (totals.get(label) ?? 0) + h)
  }

  const entries = [...totals.entries()].map(([name, value]) => ({ name, value }))
  const sum = entries.reduce((a, b) => a + b.value, 0)
  if (sum <= 0) return []

  const main: Slice[] = []
  let other = 0
  for (const e of entries) {
    if (e.value / sum < otherThreshold && entries.length > 1) {
      other += e.value
    } else {
      main.push(e)
    }
  }
  if (other > 0) {
    main.push({ name: 'Other', value: other })
  }
  return main.sort((a, b) => b.value - a.value)
}
