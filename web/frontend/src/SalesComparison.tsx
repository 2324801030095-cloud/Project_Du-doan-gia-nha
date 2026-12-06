import { useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { number, signed, type SaleArea, type TestSale } from './data'

const pageSize = 6
const errorPercent = (sale: TestSale) => 100 * (sale.predicted - sale.actual) / sale.actual

export function SalesComparison({ sales, neighborhoods, model }: {
  sales: TestSale[]; neighborhoods: SaleArea[]; model: string
}) {
  const [area, setArea] = useState('')
  const [order, setOrder] = useState('sample')
  const [page, setPage] = useState(0)
  const names = new Map(neighborhoods.map(({ id, name }) => [id, name]))
  const areas = [...new Set(sales.map((sale) => sale.neighborhood))]
    .sort((a, b) => (names.get(a) ?? a).localeCompare(names.get(b) ?? b))
  const filtered = area ? sales.filter((sale) => sale.neighborhood === area) : sales
  const sorted = order === 'error'
    ? [...filtered].sort((a, b) => Math.abs(errorPercent(b)) - Math.abs(errorPercent(a)))
    : filtered
  const scale = Math.max(1, ...filtered.flatMap((sale) => [sale.actual, sale.predicted]))
  const start = page * pageSize
  const visible = sorted.slice(start, start + pageSize)

  return <section className="panel research-panel sales-comparison" aria-label="Đối chiếu giá trên tập kiểm tra">
    <div className="sales-toolbar">
      <p>{number(sales.length)} giao dịch tập kiểm tra · Ames, 2006–2010 · Mô hình {model}</p>
      <div className="sales-filters">
        <label className="field"><span>Khu dân cư</span>
          <select value={area} onChange={(event) => { setArea(event.target.value); setPage(0) }}>
            <option value="">Tất cả khu</option>
            {areas.map((code) => <option key={code} value={code}>{names.get(code) ?? code}</option>)}
          </select>
        </label>
        <label className="field"><span>Sắp xếp</span>
          <select value={order} onChange={(event) => { setOrder(event.target.value); setPage(0) }}>
            <option value="sample">Thứ tự tập kiểm tra</option>
            <option value="error">Sai lệch lớn nhất</option>
          </select>
        </label>
      </div>
    </div>
    <div className="table-scroll" role="region" aria-label="Bảng giá bán thực tế và giá dự đoán" tabIndex={0}>
      <table className="sales-table">
        <thead><tr><th scope="col">Giao dịch</th><th scope="col">Diện tích ở</th><th scope="col">Chất lượng</th>
          <th scope="col">Năm xây</th><th scope="col">Giá bán thực tế (USD)</th>
          <th scope="col">Giá dự đoán (USD)</th><th scope="col">Sai lệch</th></tr></thead>
        <tbody>{visible.map((sale) => {
          const error = errorPercent(sale)
          return <tr key={sale.id}>
            <th scope="row"><span>{names.get(sale.neighborhood) ?? sale.neighborhood}</span>
              <small>Mã mẫu {sale.id}</small></th>
            <td>{number(sale.area)} sqft</td><td>{sale.quality}/10</td><td>{sale.built}</td>
            <td className="sales-price actual"><span>{number(sale.actual)}</span>
              <div aria-hidden="true" className="sales-track"><div style={{ width: 100 * sale.actual / scale + '%' }} /></div></td>
            <td className="sales-price predicted"><span>{number(sale.predicted)}</span>
              <div aria-hidden="true" className="sales-track"><div style={{ width: 100 * sale.predicted / scale + '%' }} /></div></td>
            <td className={Math.abs(error) >= 10 ? 'sales-large-error' : ''}>{signed(error, 1)}%</td>
          </tr>
        })}</tbody>
      </table>
    </div>
    <div className="sales-footer">
      <p>Hai cột giá dùng chung thang đo. Sai lệch dương nghĩa là dự đoán cao hơn giá bán.</p>
      <div className="sales-pagination">
        <button className="chip" aria-label="Trang trước" disabled={page === 0} onClick={() => setPage(page - 1)}><ChevronLeft size={17} /></button>
        <span role="status">{visible.length > 0 ? `${start + 1}–${start + visible.length}` : '0'} / {number(filtered.length)} giao dịch</span>
        <button className="chip" aria-label="Trang sau" disabled={start + pageSize >= filtered.length} onClick={() => setPage(page + 1)}><ChevronRight size={17} /></button>
      </div>
    </div>
  </section>
}
