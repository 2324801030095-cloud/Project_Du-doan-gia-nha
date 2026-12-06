import { useState } from 'react'
import { Info } from 'lucide-react'
import { number, signed, usd, type Config, type ResearchData, type TableData } from './data'
import { SalesComparison } from './SalesComparison'

const diagnostics = [
  ['CV theo fold', '05_so_sanh_cv', 'RMSE log của từng fold trong kiểm định chéo 5-fold trên tập train'],
  ['Tầm quan trọng', '09_tam_quan_trong_nhom', 'Mức tăng RMSE log khi xáo từng nhóm biến trên tập test'],
  ['Phần dư', '07_chan_doan_phan_du', 'Phần dư và giá dự đoán so với thực tế trên tập test'],
  ['Hệ số phạt α', '06_duong_cong_alpha', 'RMSE log kiểm định chéo theo độ mạnh phạt α'],
]
const distribution = [
  ['Phân bố giá', '01_phan_bo_gia', 'Phân bố giá bán và log(giá), 2006–2010'],
  ['Tương quan', '03_tuong_quan', 'Tương quan Spearman của các biến số với giá bán'],
  ['Diện tích và khu', '04_dien_tich_khu_vuc', 'Giá bán theo diện tích ở và khu dân cư'],
]
const hpi = [
  ['Chỉ số và dự báo', '14_du_bao_chi_so', 'Chỉ số FHFA quan sát và dự báo 5 năm'],
  ['Sai số theo tầm', '13_du_bao_sai_so_theo_tam', 'Sai số kiểm định lùi của 4 phương án theo tầm dự báo'],
]

function Gallery({ items }: { items: string[][] }) {
  const [index, setIndex] = useState(0)
  const [, source, caption] = items[index]
  return <section className="panel research-panel">
    <div className="selector" aria-label="Chọn biểu đồ">
      {items.map(([name], i) => <button className="chip" key={name} aria-pressed={i === index} onClick={() => setIndex(i)}>{name}</button>)}
    </div>
    <figure key={source}><img src={'/api/figures/' + source} alt={caption} />
      <figcaption>{caption}</figcaption></figure>
  </section>
}

function Table({ data, title, columns = data.headers, highlight }: {
  data: TableData; title: string; columns?: string[]; highlight?: string
}) {
  const indices = columns.map((column) => data.headers.indexOf(column))
  return <div className="table-scroll" tabIndex={0} role="region" aria-label={title}>
    <table><thead><tr>{columns.map((column) => <th key={column} scope="col">{column}</th>)}</tr></thead>
      <tbody>{data.rows.map((row, index) => <tr className={highlight != null && row[0] === highlight ? 'highlight' : ''} key={index}>
        {indices.map((columnIndex, cellIndex) => {
          const value = row[columnIndex]
          const column = columns[cellIndex]
          const display = typeof value !== 'number' ? value ?? '—'
            : number(value, /RMSE log|KTC|Chênh|R²/.test(column) ? 4 : Number.isInteger(value) ? 0 : 2)
          return cellIndex === 0 ? <th key={columnIndex} scope="row">{display}</th> : <td key={columnIndex}>{display}</td>
        })}
      </tr>)}</tbody>
    </table>
  </div>
}

export function Research({ page, config, data }: { page: string; config: Config; data: ResearchData }) {
  if (page === 'gia-thuc-te') return <SalesComparison sales={data.testSales} model={config.model} neighborhoods={data.neighborhoods} />
  if (page === 'chan-doan') return <Gallery items={diagnostics} />
  if (page === 'mo-hinh') {
    const best = data.models.rows.find((row) => row[0] === config.model)
    const modelMetric = (key: string) => Number(best?.[data.models.headers.indexOf(key)])
    const ridge = data.pairs.rows.find((row) => row[0] === 'Ridge' && row[1] === 'RMSE log')
    return <div className="view-stack">
      <div className="statistics" role="group" aria-label="Số liệu tóm tắt">
        <div><p>Mô hình được chọn</p><strong>{config.model}</strong></div>
        <div><p>RMSE log trên test</p><strong>{number(modelMetric('RMSE log'), 3)}</strong></div>
        <div><p>MAPE trên test</p><strong>{number(modelMetric('MAPE (%)'), 1)}%</strong></div>
      </div>
      <section className="panel research-panel"><h2>Kết quả trên tập test</h2><p>{number(config.counts.test)} căn giữ riêng. Mô hình được chọn theo RMSE log kiểm định chéo 5-fold trên tập train.</p>
        <Table data={data.models} title="Kết quả mô hình trên tập test" highlight={config.model}
          columns={['Mô hình', 'RMSE log', 'R² (log)', 'MAE (USD)', 'MAPE (%)', 'Trong ±10% (%)', 'Hạng CV', 'Hạng test']} />
        {ridge && Number(ridge[3]) <= 0 && Number(ridge[4]) >= 0 && <p className="notice"><Info size={17} />
          Huber – Ridge có chênh lệch RMSE log {signed(Number(ridge[2]), 4)} (KTC 95% từ {number(Number(ridge[3]), 4)} đến {number(Number(ridge[4]), 4)}).
          Khoảng chứa 0 nên chưa đủ bằng chứng về chênh lệch.</p>}
      </section>
      <section className="panel research-panel"><h2>Kiểm định chéo và so sánh cặp</h2>
        <details><summary>Điểm kiểm định chéo 5-fold</summary><Table data={data.cv} title="Kiểm định chéo theo mô hình" highlight={config.model} /></details>
        <details><summary>Chênh lệch và khoảng tin cậy 95%</summary><Table data={data.pairs} title="So sánh cặp" /></details>
      </section>
    </div>
  }
  if (page === 'chi-so-fhfa') return <div className="view-stack">
    <section className="panel research-panel"><h2>Sai số kiểm định lùi</h2>
      <p>Phương án được chọn là <strong>{data.forecastModel}</strong>. Mỗi lần kiểm tra chỉ dùng số liệu đến quý gốc để dự báo 1–20 quý. Các sai số trong bảng tính theo RMSE log (%).</p>
      <Table data={data.backtest} title="Sai số dự báo chỉ số FHFA" highlight={data.forecastModel} /></section>
    <section className="panel research-panel"><h2>Độ phủ theo tầm dự báo chỉ số</h2>
      <Table data={data.coverage} title="Độ phủ dự báo chỉ số" />
      <p className="notice"><Info size={17} /> Độ phủ này đo trên chỉ số vùng. Dải giá trong công cụ định giá được trình bày như một kịch bản tham khảo.</p></section>
    <Gallery items={hpi} />
  </div>
  if (page === 'lam-sach') return <div className="view-stack">
    <section className="panel research-panel"><h2>Dữ liệu trước và sau làm sạch</h2>
      <figure><img src="/api/figures/15_truoc_sau_lam_sach" alt="Ba biểu đồ: diện tích và giá với 5 căn bị loại, số ô thiếu trước và sau làm sạch, RMSE log của mô hình theo từng phương án" />
        <figcaption>(1) 5 căn trên 4.000 sqft bị loại. (2) Số ô thiếu giảm từ 15.749 còn 491 vì phần lớn NA nghĩa là “không có”. (3) RMSE log của {config.model} theo từng phương án.</figcaption></figure>
    </section>
    <section className="panel research-panel"><h2>Kết quả đối chiếu</h2>
      <p>Cùng mô hình {config.model} và cùng siêu tham số. Phương án làm sạch loại 5 căn trên 4.000 sqft, điền giá trị thiếu có nghĩa “không có” và tạo 5 biến tổng hợp.</p>
      <Table data={data.cleaning} title="Kết quả trước và sau làm sạch"
        columns={['Phương án', 'Cách chấm', 'Số căn train', 'Số căn test', 'RMSE log', 'MAE (USD)', 'MAPE (%)']} />
      <p className="notice"><Info size={17} /> So sánh trên cùng 585 căn test giúp đánh giá tác động của làm sạch. Khi tự chia từng bộ dữ liệu, các tập test khác nhau.</p>
    </section>
    <section className="panel research-panel"><h2>Chênh lệch trên cùng tập test</h2>
      <Table data={data.cleaningInterval} title="Khoảng tin cậy của chênh lệch trước và sau làm sạch" />
    </section>
  </div>

  return <div className="view-stack">
    <div className="statistics" role="group" aria-label="Số liệu tóm tắt">
      <div><p>Giao dịch gốc</p><strong>{number(config.counts.goc)}</strong></div>
      <div><p>Sau làm sạch</p><strong>{number(config.counts.sau_lam_sach)}</strong></div>
      <div><p>Tập train</p><strong>{number(config.counts.train)}</strong></div>
      <div><p>Tập test</p><strong>{number(config.counts.test)}</strong></div>
    </div>
    <section className="panel research-panel"><h2>Nguồn dữ liệu</h2>
      <p><strong>Ames Housing</strong> (De Cock, 2011) ghi nhận các giao dịch nhà ở tại Ames, Iowa giai đoạn 2006–2010. Mô hình học trên log của giá bán theo USD.</p>
      <p><strong>FHFA House Price Index</strong> vùng Ames (<code>ATNHPIUS11180Q</code>) từ {data.hpi.first} đến {data.hpi.last}, gồm {number(data.hpi.count)} quý.</p>
    </section>
    <Gallery items={distribution} />
    <section className="panel research-panel"><h2>Giá bán trung vị theo khu</h2><p>Giao dịch 2006–2010 sau làm sạch.</p>
      <Table title="Giá trung vị theo khu" data={{
        headers: ['Khu dân cư', 'Số giao dịch', 'Giá trung vị (USD)'],
        rows: data.neighborhoods.map((area) => [area.name + ' (' + area.id + ')', area.count, usd(area.median)]),
      }} />
    </section>
  </div>
}
