import { ArrowRight, CalendarDays, Info, TrendingUp, ChevronDown, TriangleAlert } from 'lucide-react'
import { Area, CartesianGrid, ComposedChart, Line, ReferenceDot, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { number, signed, usd, type Point, type Valuation } from './data'

const DAY = 86_400_000
const toTime = (iso: string) => Date.parse(iso + 'T00:00:00Z')
const dateText = (time: number) => new Date(time).toLocaleDateString('vi-VN', { timeZone: 'UTC' })
const quickDays = [7, 30, 45, 90, 180, 365, 730, 1095, 1825]

/** Giá tại một ngày: nội suy tuyến tính trên log giữa hai quý kề nhau (mỗi quý gắn với ngày giữa quý).
 * Trước ngày giữa quý mới nhất có số liệu thì dùng giá trị của quý đó; sau quý cuối của kịch bản thì không có. */
export function atDate(rows: Point[], rmse: number[], time: number) {
  const times = rows.map((row) => toTime(row.date))
  if (time > times[times.length - 1]) return null
  const i = Math.max(0, times.findIndex((t, k) => time <= times[k + 1]))
  const w = time <= times[0] ? 0 : (time - times[i]) / (times[i + 1] - times[i])
  const mix = (a: number, b: number) => Math.exp(Math.log(a) + (Math.log(b) - Math.log(a)) * w)
  const a = rows[i], b = rows[Math.min(i + 1, rows.length - 1)]
  return { price: mix(a.price, b.price), low: mix(a.low, b.low), high: mix(a.high, b.high), from: w >= 1 ? b.quarter : a.quarter, to: b.quarter,
    interpolated: w > 0 && w < 1, error: rmse.length ? rmse[i] + ((rmse[i + 1] ?? rmse[i]) - rmse[i]) * w : null }
}

const quarterOf = (time: number) => { const d = new Date(time); return 'Q' + (Math.floor(d.getUTCMonth() / 3) + 1) + '/' + d.getUTCFullYear() }

/** `days` (số ngày từ hôm nay) là nguồn duy nhất: ô nhập, thanh quý, số liệu và điểm trên biểu đồ đều đọc từ đó.
 * Nằm ở component cha để còn nguyên khi chuyển trang. null = mặc định là quý thứ 4 của kịch bản. */
export default function Forecast({ result, days, setDays, estimate }: {
  result: Valuation | null; days: number | null; setDays: (days: number) => void; estimate: () => void
}) {
  if (!result) return <section className="panel empty"><TrendingUp size={28} /><h2>Chưa có căn để dự báo</h2>
    <p>Định giá một căn để xem kịch bản giá theo quý.</p><button className="primary" onClick={estimate}>Mở công cụ định giá <ArrowRight size={17} /></button></section>

  const rows = result.forecast.map((point) => ({ ...point, t: toTime(point.date), band: [point.low, point.high] as [number, number] }))
  const latest = rows[0]
  const now = new Date()
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())
  const daysTo = (row: Point) => Math.max(0, Math.round((toTime(row.date) - today) / DAY))
  const maxDays = Math.max(0, Math.floor((toTime(rows[rows.length - 1].date) - today) / DAY))
  const requested = days ?? daysTo(rows[Math.min(4, rows.length - 1)])
  const shownDays = Math.min(Math.max(0, Math.round(requested) || 0), maxDays)
  const target = today + shownDays * DAY
  const point = atDate(result.forecast, result.forecastRmse ?? [], target)
  const coverage = result.forecastCoverage ?? {}
  const rmse = result.forecastRmse ?? []
  const pct = (value: number | undefined) => value == null ? '—' : number(value, 0) + '%'

  return <section className="panel forecast">
    <div className="panel-title">
      <div><h2>Kịch bản giá căn đã định giá</h2><p>{result.neighborhood?.name ?? 'Ames'} · {latest.quarter} – {rows.at(-1)?.quarter}</p></div>
    </div>
    <section className="day-view" aria-labelledby="day-view-title">
      <h3 id="day-view-title">Xem theo số ngày tới</h3>
      <div className="day-input">
        <label className="field"><span>Số ngày tính từ hôm nay ({dateText(today)}), tối đa {number(maxDays)}</span>
          <input type="number" min={0} max={maxDays} step={1} value={Number.isNaN(days) ? '' : (days ?? shownDays)} inputMode="numeric"
            onChange={(event) => setDays(event.target.valueAsNumber)} /></label>
        <div className="selector" aria-label="Chọn nhanh số ngày">
          {quickDays.filter((d) => d <= maxDays).map((d) => <button key={d} className="chip" aria-pressed={shownDays === d}
            onClick={() => setDays(d)}>{d < 365 ? d + ' ngày' : d / 365 + ' năm'}</button>)}
        </div>
      </div>
      {point && <>
        <div className="forecast-metrics">
          <div><p>Giá kịch bản · ngày {dateText(target)}</p><strong>{usd(point.price)}</strong></div>
          <div><p>Dải thấp – cao</p><strong>{number(point.low / 1000)}–{number(point.high / 1000)} nghìn USD</strong></div>
          <div><p>So với {latest.quarter} (quý mới nhất có số liệu)</p><strong>{signed(100 * (point.price / latest.price - 1), 1)}%</strong></div>
        </div>
        <p className="notice"><Info size={17} /> <span>
          {days != null && shownDays !== days && <>Đã giới hạn trong 0–{number(maxDays)} ngày. </>}
          {point.interpolated ? <>Ngày {dateText(target)} nằm giữa {point.from} và {point.to}: giá được <b>nội suy</b> giữa hai quý, không phải số liệu theo ngày. </>
            : <>Ngày {dateText(target)} dùng đúng giá trị của {point.from}. </>}
          {point.error != null && <>Sai số dự báo chỉ số vùng điển hình ở tầm này khoảng ±{number(100 * point.error, 1)}% (RMSE log khi kiểm tra lùi), chưa tính sai số định giá căn nhà.</>}
        </span></p>
      </>}
    </section>
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={rows} margin={{ top: 10, right: 30, bottom: 0, left: 0 }} accessibilityLayer>
          <CartesianGrid vertical={false} stroke="#e2e9e3" />
          <XAxis dataKey="t" type="number" scale="time" domain={[rows[0].t, rows[rows.length - 1].t]}
            ticks={rows.filter((_, k) => k % 4 === 0).map((row) => row.t)}
            tickFormatter={(time: number) => rows.find((row) => row.t === time)?.quarter ?? ''}
            tickLine={false} axisLine={false} tickMargin={10} />
          <YAxis tickFormatter={(value: number) => number(value / 1000) + 'k'} domain={['auto', 'auto']}
            tickLine={false} axisLine={false} width={44} />
          <Tooltip trigger="click" allowEscapeViewBox={{ x: false, y: false }}
            contentStyle={{ maxWidth: 205, whiteSpace: 'normal', borderRadius: 8 }}
            itemStyle={{ color: '#173e33' }} labelFormatter={(time) => dateText(Number(time)) + ' · ' + quarterOf(Number(time))}
            formatter={(value) => Array.isArray(value) ? value.map(Number).map(usd).join(' – ') : usd(Number(value))} />
          <Area dataKey="band" name="Dải thấp – cao" stroke="none" fill="#c9e7d7" isAnimationActive={false} />
          <Line dataKey="price" name="Kịch bản cơ sở" stroke="#0f6b58" strokeWidth={3} dot={false} isAnimationActive={false} />
          {point && <ReferenceLine x={target} stroke="#0f6b58" strokeDasharray="4 4" />}
          {point && <ReferenceDot x={target} y={point.price} r={6} fill="#0f6b58" stroke="white" strokeWidth={2} />}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
    <p className="chart-key"><span><i /> Kịch bản cơ sở</span><span><i /> Dải thấp – cao</span><span>Đơn vị USD</span></p>
    <label className="field forecast-slider"><span><CalendarDays size={16} /> Quý muốn xem <strong>{quarterOf(target)} · ngày {dateText(target)} · {number(shownDays)} ngày tới</strong></span>
      <input type="range" min={0} max={maxDays} step={1} value={shownDays} aria-valuetext={quarterOf(target)}
        onChange={(event) => setDays(event.target.valueAsNumber)} /></label>
    <section className="limits" aria-labelledby="limits-title">
      <h3 id="limits-title"><TriangleAlert size={18} /> Giới hạn của phần dự đoán tương lai</h3>
      <ul>
        <li><b>Chỉ số FHFA chỉ có theo quý.</b> Giá theo ngày là nội suy giữa hai quý, nên 45 ngày hay 47 ngày khác nhau chỉ vì nội suy, không mang thêm thông tin. Độ phân giải thật là 1 quý.</li>
        <li><b>Quý mới nhất có số liệu là {latest.quarter}.</b> Mọi ngày sau giữa quý đó, kể cả hôm nay, đều là dự báo.</li>
        <li><b>Dải thấp – cao không phải khoảng tin cậy 80%.</b> Khi kiểm tra lùi, dải chỉ chứa giá trị thật {pct(coverage['1 quý'])} số lần ở tầm 1 quý, {pct(coverage['4 quý'])} ở 1 năm, {pct(coverage['8 quý'])} ở 2 năm và {pct(coverage['20 quý'])} ở 5 năm.</li>
        <li><b>Sai số tăng nhanh theo tầm.</b> RMSE log của dự báo chỉ số khoảng {rmse[4] != null ? number(100 * rmse[4], 1) : '—'}% ở 1 năm và {rmse[20] != null ? number(100 * rmse[20], 1) : '—'}% ở 5 năm.</li>
        <li><b>{result.forecastModel} chỉ học từ chuỗi giá quá khứ.</b> Mô hình không báo trước được bước ngoặt như khủng hoảng 2008, lãi suất hay chính sách nhà ở.</li>
        <li><b>Chỉ số là của cả vùng Ames.</b> Mọi khu, mọi căn được giả định tăng giá như nhau; cải tạo, xuống cấp hay đặc điểm riêng của căn không được tính.</li>
        <li><b>Giá gốc là giá mô hình học trên giao dịch 2006–2010.</b> Sai số định giá (MAPE khoảng 11,5% khi nhập qua form) cộng dồn với sai số chỉ số.</li>
        <li>Đây là kịch bản tham khảo cho đồ án, <b>không phải thẩm định giá hay lời khuyên mua bán</b>.</li>
      </ul>
    </section>
    <p className="notice"><Info size={17} /> Kịch bản tham khảo từ chỉ số FHFA ({result.forecastModel}). Dải thấp – cao gộp sai số định giá căn nhà và sai số dự báo chỉ số vùng.</p>
    <details className="forecast-table"><summary>Xem số liệu theo quý <ChevronDown size={16} /></summary>
      <div className="table-scroll" role="region" aria-label="Bảng giá dự báo theo quý" tabIndex={0}>
        <table><thead><tr><th>Quý</th><th>Kịch bản thấp</th><th>Kịch bản cơ sở</th><th>Kịch bản cao</th></tr></thead>
          <tbody>{result.forecast.map((row) => <tr key={row.quarter}><th scope="row">{row.quarter}</th>
            <td>{usd(row.low)}</td><td>{usd(row.price)}</td><td>{usd(row.high)}</td></tr>)}</tbody>
        </table>
      </div>
    </details>
  </section>
}
