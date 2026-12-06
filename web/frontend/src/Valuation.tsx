import { useEffect, useState, type FormEvent } from 'react'
import {
  ArrowRight, ChevronDown, Table2,
  Info, MapPin, TrendingUp,
} from 'lucide-react'
import { number, signed, usd, type Config, type House as HouseValues, type Valuation } from './data'

type NumericKey = { [K in keyof HouseValues]: HouseValues[K] extends number ? K : never }[keyof HouseValues]

interface EstimateProps {
  config: Config
  values: HouseValues
  setValues: (values: HouseValues) => void
  result: Valuation | null
  pending: boolean
  error: string
  predict: () => void
  openForecast: () => void
}

/** Ô gõ tên khu có gợi ý (datalist): gõ để lọc hoặc bấm mũi tên để chọn. Chỉ nhận khu mô hình đã học. */
function NeighborhoodField({ areas, value, onChange }: {
  areas: { id: string; name: string; count: number }[]; value: string; onChange: (id: string) => void
}) {
  const current = areas.find((area) => area.id === value)?.name ?? ''
  const [text, setText] = useState(current)
  const match = (input: string) => areas.find((area) => area.name.toLowerCase() === input.trim().toLowerCase() || area.id.toLowerCase() === input.trim().toLowerCase())
  const invalid = text.trim() !== '' && !match(text)
  // căn mẫu hoặc nơi khác đổi khu từ bên ngoài thì ô gõ hiện đúng tên khu đó
  useEffect(() => { if (match(text)?.id !== value) setText(current) }, [value])
  return <label className="field wide">
    <span>Khu dân cư</span>
    <input type="text" list="khu-list" value={text} autoComplete="off" placeholder={`Gõ để lọc hoặc bấm để xem ${areas.length} khu (vd: North Ames)`}
      aria-invalid={invalid} aria-describedby={invalid ? 'khu-hint' : undefined}
      onChange={(event) => { setText(event.target.value); const found = match(event.target.value); if (found) onChange(found.id) }}
      onFocus={(event) => event.target.select()}
      onBlur={() => setText(match(text) ? match(text)!.name : current)} />
    <datalist id="khu-list">{areas.map(({ id, name }) => <option key={id} value={name} />)}</datalist>
    {invalid && <small id="khu-hint" className="field-error" role="alert">Không có khu này trong dữ liệu Ames. Chọn một khu trong danh sách gợi ý.</small>}
  </label>
}

export function Estimate({ config, values, setValues, result, pending, error, predict, openForecast }: EstimateProps) {
  const [preset, setPreset] = useState('')
  const update = <K extends keyof HouseValues>(key: K, value: HouseValues[K]) => {
    setPreset('')
    setValues({ ...values, [key]: value })
  }
  const numeric = (key: NumericKey, label: string, min: number, max: number, unit?: string) => (
    <label className="field" key={key}>
      <span>{label}</span>
      <span className="field-control">
        <input type="number" min={min} max={max} required value={Number.isNaN(values[key]) ? '' : values[key]}
          onChange={(event) => update(key, event.currentTarget.valueAsNumber)} />
        {unit && <small>{unit}</small>}
      </span>
    </label>
  )
  const dropdown = (key: 'bep' | 'dieu_kien_ban', label: string, entries: Record<string, string>) => (
    <label className="field">
      <span>{label}</span>
      <select value={values[key]} onChange={(event) => update(key, event.target.value)}>
        {Object.entries(entries).map(([id, label]) => <option value={id} key={id}>{label}</option>)}
      </select>
    </label>
  )
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    predict()
  }

  return <>
    <div className="estimator-grid">
      <form className="panel property-form" id="valuation-form" onSubmit={submit} onInvalidCapture={(event) => {
        const group = (event.target as HTMLElement).closest('details')
        if (group) group.open = true
      }}>
        <div className="panel-title"><h2>Thông tin căn nhà</h2></div>

        <div className="preset-row" aria-label="Căn mẫu">
          <span>Nhà mẫu</span>
          <div className="presets">
            {config.presets.map(({ name, values }) => {
              const label = name.split(' – ').at(-1)
              return <button type="button" key={name} title={name} className="chip"
                aria-pressed={name === preset} onClick={() => { setPreset(name); setValues(values) }}>{label}</button>
            })}
          </div>
        </div>

        <div className="form-fields">
          <NeighborhoodField areas={config.neighborhoods} value={values.khu} onChange={(id) => update('khu', id)} />
          {numeric('dien_tich_o', 'Diện tích ở', 400, 4000, 'sqft')}
          {numeric('nam_xay', 'Năm xây', 1872, 2010)}
          <label className="field range-field">
            <span>Chất lượng tổng thể</span>
            <span className="range-control">
              <input type="range" min={1} max={10} value={values.chat_luong} aria-valuetext={values.chat_luong + ' trên 10'}
                onChange={(event) => update('chat_luong', event.target.valueAsNumber)} />
              <output>{values.chat_luong}/10</output>
            </span>
          </label>
          {numeric('cho_gara', 'Số chỗ gara', 0, 4)}
        </div>

        <div className="advanced-fields">
          <details>
            <summary>Diện tích và kết cấu <ChevronDown size={16} /></summary>
            <div className="form-fields">
              {numeric('dien_tich_ham', 'Diện tích tầng hầm', 0, 3000, 'sqft')}
              {numeric('dien_tich_dat', 'Diện tích lô đất', 1300, 60000, 'sqft')}
              <label className="check wide"><input type="checkbox" checked={values.hai_tang}
                onChange={(event) => update('hai_tang', event.target.checked)} /> Nhà 2 tầng</label>
            </div>
          </details>
          <details>
            <summary>Tình trạng và cải tạo <ChevronDown size={16} /></summary>
            <div className="form-fields">
              {numeric('tinh_trang', 'Tình trạng hiện tại (1–9)', 1, 9)}
              {numeric('nam_cai_tao', 'Năm cải tạo', 1872, 2010)}
              <p className="field-hint wide">Nếu chưa cải tạo, nhập năm xây.</p>
            </div>
          </details>
          <details>
            <summary>Tiện nghi và điều kiện bán <ChevronDown size={16} /></summary>
            <div className="form-fields">
              {dropdown('bep', 'Chất lượng bếp', config.kitchen)}
              {dropdown('dieu_kien_ban', 'Điều kiện bán', config.sale)}
              {numeric('phong_tam', 'Phòng tắm đầy đủ', 0, 4)}
              {numeric('phong_tam_nho', 'Phòng tắm nửa', 0, 2)}
              {numeric('lo_suoi', 'Số lò sưởi', 0, 3)}
              <label className="check"><input type="checkbox" checked={values.dieu_hoa}
                onChange={(event) => update('dieu_hoa', event.target.checked)} /> Điều hòa trung tâm</label>
            </div>
          </details>
        </div>

        <button className="primary" disabled={pending}>
          {pending ? 'Đang định giá…' : 'Định giá căn nhà'} <ArrowRight size={17} className="button-arrow" /></button>
        {error && <p className="notice error" role="alert"><Info size={17} />{error}</p>}
      </form>

      <div className="panel result-column" aria-busy={pending}>
        <section className="result-hero" id="valuation-result" tabIndex={-1} aria-label="Kết quả định giá">
          <div className="result-value" aria-live="polite">
            <div className="result-top">
              <h2>Giá quy đổi tham khảo</h2>
              <span className="result-quarter">{result?.currentQuarter ?? 'FHFA'}</span>
            </div>
            {result ? <p><strong>{number(result.currentPrice)}</strong> <span>USD</span></p>
              : <p className="result-empty">{pending ? 'Đang tính…' : 'Chưa có kết quả'}</p>}
          </div>
          {result && <div className="hero-note">
            <span>Giá mô hình × {number(result.factor, 2)} theo chỉ số FHFA vùng Ames. Mô hình {config.model}.</span>
          </div>}
        </section>

        {result && <>
          <section className="estimate-metrics">
            <div><p>Giá mô hình · {result.baseQuarter}</p><strong>{usd(result.modelPrice)}</strong></div>
            <div><p>Khoảng dự đoán 80% · {result.baseQuarter}</p>
              <strong>{number(result.modelLow / 1000)}–{number(result.modelHigh / 1000)} nghìn USD</strong></div>
            <p className="coverage"><Info size={15} /> Kiểm tra trên {number(config.coverageCount ?? config.counts.test)} căn test{config.formMape != null && ' chỉ nhập 16 trường như form này'}: khoảng 80% chứa giá thật của {number(config.coverage * 100, 1)}% số căn{config.formMape != null && <>, sai số trung bình (MAPE) khoảng {number(config.formMape, 1)}%</>}.</p>
          </section>
          <section className="house-summary">
            <div className="panel-title"><MapPin size={16} />
              <div><h2>Căn đã định giá</h2>
                <p>{result.neighborhood?.name ?? 'Ames'}{result.neighborhood && ' · ' + number(result.neighborhood.count) + ' giao dịch lịch sử'}</p></div>
            </div>
            {result.neighborhood && <p className="area-price">Giá trung vị của khu <strong>{usd(result.neighborhood.median)}</strong></p>}
            <details><summary>Xem thông số đã gửi <ChevronDown size={16} /></summary><p>{result.summary}</p></details>
            {result.warning && <p className="notice" role="status"><Info size={16} />{result.warning}</p>}
          </section>
          <button className="forecast-link" onClick={openForecast}><span><TrendingUp size={18} /> Xem xu hướng giá 5 năm</span><ArrowRight size={18} /></button>
          <a className="forecast-link" href="#gia-thuc-te"><span><Table2 size={18} /> So với giá bán thực tế</span><ArrowRight size={18} /></a>
        </>}
      </div>
    </div>
    {result && <section className="panel what-if">
      <details><summary><span>Nếu thay đổi một yếu tố</span><ChevronDown size={17} /></summary>
        <p>Thay từng yếu tố và so với giá mô hình theo mặt bằng 2010. Mức thay đổi dừng ở giới hạn của form.</p>
        <div className="table-scroll" tabIndex={0} role="region" aria-label="Bảng tác động khi đổi thông số">
          <table><thead><tr><th>Thay đổi</th><th>Mức áp dụng</th><th>Giá mô hình mới</th><th>Chênh lệch</th></tr></thead>
            <tbody>{result.changes.map((change) => <tr key={change.name}><th scope="row">{change.name}</th>
              <td>{number(change.before)} → {number(change.after)}</td><td>{usd(change.price)}</td>
              <td>{signed(change.price - result.modelPrice)} USD ({signed(100 * (change.price / result.modelPrice - 1), 1)}%)</td>
            </tr>)}</tbody>
          </table>
        </div>
      </details>
    </section>}
  </>
}
