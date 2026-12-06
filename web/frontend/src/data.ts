export interface House {
  khu: string
  dien_tich_o: number
  hai_tang: boolean
  chat_luong: number
  tinh_trang: number
  nam_xay: number
  nam_cai_tao: number
  dien_tich_ham: number
  cho_gara: number
  phong_tam: number
  phong_tam_nho: number
  dien_tich_dat: number
  bep: string
  lo_suoi: number
  dieu_hoa: boolean
  dieu_kien_ban: string
}

interface Area {
  id: string
  name: string
  count: number
}

export interface SaleArea extends Area {
  median: number
}

export interface Config {
  defaults: House
  presets: { name: string; values: House }[]
  neighborhoods: Area[]
  kitchen: Record<string, string>
  sale: Record<string, string>
  model: string
  counts: { goc: number; sau_lam_sach: number; train: number; test: number }
  coverage: number
  coverageCount?: number
  formMape?: number | null
}

export interface Point {
  step: number
  quarter: string
  date: string
  price: number
  low: number
  high: number
}

export interface Valuation {
  summary: string
  warning: string | null
  baseQuarter: string
  currentQuarter: string
  modelPrice: number
  modelLow: number
  modelHigh: number
  currentPrice: number
  factor: number
  forecastModel: string
  forecast: Point[]
  forecastRmse: number[]
  forecastCoverage: Record<string, number>
  changes: { name: string; before: number; after: number; price: number }[]
  neighborhood: SaleArea | null
}

export type Cell = string | number | null

export interface TableData {
  headers: string[]
  rows: Cell[][]
}

export interface TestSale {
  id: number
  neighborhood: string
  area: number
  quality: number
  built: number
  actual: number
  predicted: number
}

export interface ResearchData {
  models: TableData
  cv: TableData
  pairs: TableData
  testSales: TestSale[]
  forecastModel: string
  backtest: TableData
  coverage: TableData
  cleaning: TableData
  cleaningInterval: TableData
  neighborhoods: SaleArea[]
  modelCoverage: number
  hpi: { first: string; last: string; count: number }
}

export const number = (value: number, digits = 0) =>
  new Intl.NumberFormat('vi-VN', { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value)
export const usd = (value: number) => number(value) + ' USD'
export const signed = (value: number, digits = 0) => (value > 0 ? '+' : '') + number(value, digits)

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch('/api/' + path, init)
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(typeof error?.detail === 'string' ? error.detail : 'Không xử lý được yêu cầu. Hãy kiểm tra thông tin và thử lại.')
  }
  return response.json()
}

export function describeError(error: unknown) {
  return error instanceof TypeError
    ? 'Không kết nối được với máy chủ định giá. Hãy thử lại khi máy chủ đã chạy.'
    : error instanceof Error ? error.message : 'Có lỗi xảy ra. Hãy thử lại.'
}
