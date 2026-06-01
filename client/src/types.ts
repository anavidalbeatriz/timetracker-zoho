/** Row shape matches Zoho Timelogs.csv columns */
export type TimelogRow = Record<string, string>

export interface TimelogsApiResponse {
  rows: TimelogRow[]
  warnings: string[]
  stats: {
    row_count: number
    total_hours: number
  }
}

export interface UploadApiResponse {
  appended: number
  skipped: number
  warnings: string[]
}
