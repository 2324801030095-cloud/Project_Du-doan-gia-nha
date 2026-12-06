import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowRight, BotMessageSquare, ChartNoAxesCombined, Database, House, MapPin, PanelLeftClose, PanelLeftOpen,
} from 'lucide-react'
import '@fontsource/poppins/400.css'
import '@fontsource/poppins/500.css'
import '@fontsource/poppins/600.css'
import '@fontsource/poppins/700.css'
import '@fontsource/poppins/800.css'
import '@fontsource/be-vietnam-pro/400.css'
import '@fontsource/be-vietnam-pro/500.css'
import '@fontsource/be-vietnam-pro/600.css'
import '@fontsource/be-vietnam-pro/700.css'
import '@fontsource/be-vietnam-pro/800.css'
import { describeError, number, request, type Config, type House as HouseValues, type ResearchData, type Valuation } from './data'
import { Estimate } from './Valuation'
import { Research } from './Research'
import { Assistant } from './Assistant'
import './style.css'

const Forecast = lazy(() => import('./Forecast'))

const groups = [
  {
    label: 'Định giá', Icon: House, pages: [
      { id: 'dinh-gia', label: 'Định giá căn nhà', title: 'Định giá nhà tại Ames', description: '' },
      { id: 'xu-huong', label: 'Xu hướng 5 năm', title: 'Xu hướng giá 5 năm', description: 'Theo dõi kịch bản giá theo quý của căn nhà đã định giá.' },
    ],
  },
  {
    label: 'Mô hình', Icon: ChartNoAxesCombined, pages: [
      { id: 'mo-hinh', label: 'So sánh', title: 'So sánh mô hình', description: 'Bảy mô hình hồi quy tuyến tính và một mốc so sánh theo khu vực.' },
      { id: 'gia-thuc-te', label: 'Giá thực tế', title: 'Giá bán và giá dự đoán', description: '' },
      { id: 'chan-doan', label: 'Chẩn đoán', title: 'Chẩn đoán mô hình', description: 'Xem kết quả kiểm định chéo, phần dư và tầm quan trọng của các nhóm biến.' },
      { id: 'chi-so-fhfa', label: 'Chỉ số FHFA', title: 'Dự báo chỉ số FHFA', description: 'Đánh giá các phương án dự báo chỉ số giá nhà vùng Ames.' },
    ],
  },
  {
    label: 'Dữ liệu', Icon: Database, pages: [
      { id: 'du-lieu', label: 'Ames Housing', title: 'Bộ dữ liệu Ames Housing', description: 'Khám phá nguồn dữ liệu, phân bố giá bán và các khu dân cư.' },
      { id: 'lam-sach', label: 'Làm sạch', title: 'Trước và sau làm sạch', description: 'Xem dữ liệu đầu vào ảnh hưởng thế nào đến kết quả hồi quy.' },
    ],
  },
  {
    label: 'Trợ lý', Icon: BotMessageSquare, pages: [
      { id: 'tro-ly', label: 'Trợ lý AI', title: 'Trợ lý AI', description: 'Hỏi bằng tiếng Việt; trợ lý gọi mô hình của đề tài để định giá và tra số liệu.' },
    ],
  },
]
const pages = groups.flatMap((group) => group.pages)
const initialPage = () => pages.find((page) => '#' + page.id === location.hash)?.id ?? pages[0].id

function App() {
  const [pageId, setPageId] = useState(initialPage)
  const [collapsed, setCollapsed] = useState(false)
  const [config, setConfig] = useState<Config | null>(null)
  const [values, setValues] = useState<HouseValues | null>(null)
  const [result, setResult] = useState<Valuation | null>(null)
  const [days, setDays] = useState<number | null>(null)
  const [pending, setPending] = useState(false)
  const [predictionError, setPredictionError] = useState('')
  const [configError, setConfigError] = useState('')
  const [research, setResearch] = useState<ResearchData | null>(null)
  const [researchError, setResearchError] = useState('')
  const title = useRef<HTMLHeadingElement>(null)
  const group = groups.find((item) => item.pages.some((page) => page.id === pageId)) ?? groups[0]
  const page = group.pages.find((page) => page.id === pageId) ?? group.pages[0]
  const isResearch = group === groups[1] || group === groups[2]

  async function predict(input: HouseValues, submitted = false) {
    setPending(true)
    setPredictionError('')
    try {
      const output = await request<Valuation>('valuation', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(input),
      })
      setResult(output)
      if (submitted && initialPage() === 'dinh-gia') {
        const form = document.getElementById('valuation-form')
        const summary = document.getElementById('valuation-result')
        if (form && summary && summary.getBoundingClientRect().top >= form.getBoundingClientRect().bottom) {
          summary.focus()
        }
      }
    } catch (error) {
      setPredictionError(describeError(error))
    } finally {
      setPending(false)
    }
  }

  async function loadConfig() {
    setConfigError('')
    try {
      const loaded = await request<Config>('config')
      setConfig(loaded)
      setValues(loaded.defaults)
      void predict(loaded.defaults)
    } catch (error) {
      setConfigError(describeError(error))
    }
  }

  async function loadResearch() {
    setResearchError('')
    try {
      setResearch(await request<ResearchData>('research'))
    } catch (error) {
      setResearchError(describeError(error))
    }
  }

  useEffect(() => {
    function routeChanged() {
      setPageId(initialPage())
      window.scrollTo(0, 0)
      title.current?.focus({ preventScroll: true })
    }
    window.addEventListener('hashchange', routeChanged)
    void loadConfig()
    return () => window.removeEventListener('hashchange', routeChanged)
  }, [])

  useEffect(() => {
    document.title = page.title + ' · Ames Housing'
  }, [page.title])

  useEffect(() => {
    if (isResearch && !research) void loadResearch()
  }, [isResearch, research])

  return <div className={'app-shell' + (collapsed ? ' collapsed' : '')}>
    <a className="skip-link" href="#main-content" onClick={(event) => { event.preventDefault(); title.current?.focus() }}>Đến nội dung chính</a>
    <aside className="activity-bar">
      <a className="brand" href="#dinh-gia" aria-label="Ames Housing, trang định giá">
        <span className="brand-mark"><House size={24} strokeWidth={2} /></span>
        <span className="brand-name">Ames Housing</span>
      </a>
      <nav aria-label="Activity Bar">
        {groups.map(({ label, Icon, pages }) => <a href={'#' + pages[0].id} key={label}
          className={'activity-item' + (group.label === label ? ' selected' : '')}
          aria-label={label} aria-current={group.label === label ? 'true' : undefined}>
          <Icon size={21} /><span>{label}</span><span className="nav-tooltip" aria-hidden="true">{label}</span>
        </a>)}
      </nav>
      <div className="activity-footer">
        <button className="collapse-button" aria-label={collapsed ? 'Mở rộng Activity Bar' : 'Thu gọn Activity Bar'}
          title={collapsed ? 'Mở rộng Activity Bar' : 'Thu gọn Activity Bar'} aria-expanded={!collapsed}
          onClick={() => setCollapsed(!collapsed)}>{collapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
          <span>Thu gọn</span></button>
      </div>
    </aside>
    <div className="workspace">
      <header className="topbar">
        <nav className="section-nav" aria-label={'Trang trong mục ' + group.label}>
          {group.pages.map((item) => <a key={item.id} href={'#' + item.id}
            aria-current={pageId === item.id ? 'page' : undefined}>{item.label}</a>)}
        </nav>
        <span className="location"><MapPin size={16} /> Ames, Iowa</span>
      </header>

      <main id="main-content">
        <div className="page-intro">
          <div><h1 tabIndex={-1} ref={title}>{page.title}</h1>{page.description && <p>{page.description}</p>}</div>
        </div>
        {!config && (configError ? <section className="panel empty" role="alert">
          <p>{configError}</p><button className="primary" onClick={loadConfig}>Thử lại <ArrowRight size={17} /></button></section>
          : <p className="panel empty" role="status">Đang nạp dữ liệu Ames…</p>)}

        {config && values && pageId === 'dinh-gia' && <Estimate config={config} values={values} setValues={setValues}
          result={result} pending={pending} error={predictionError} predict={() => void predict(values, true)}
          openForecast={() => { location.hash = 'xu-huong' }} />}
        {config && pageId === 'xu-huong' && (pending && !result ? <p role="status">Đang tính kịch bản…</p>
          : <Suspense fallback={<p role="status">Đang nạp biểu đồ…</p>}>
            <Forecast result={result} days={days} setDays={setDays} estimate={() => { location.hash = 'dinh-gia' }} />
          </Suspense>)}

        {config && pageId === 'tro-ly' && <Assistant />}
        {config && isResearch && (research ? <Research key={pageId} page={pageId} config={config} data={research} />
          : researchError ? <section className="panel empty" role="alert"><p>{researchError}</p>
            <button className="primary" onClick={loadResearch}>Thử lại <ArrowRight size={17} /></button></section>
            : <p className="panel empty" role="status">Đang nạp kết quả thực nghiệm…</p>)}
        <footer className="page-footer"><span>Ames Housing · {config ? number(config.counts.goc) + ' giao dịch' : 'Dữ liệu giao dịch'} · 2006–2010</span>
          <span>Chỉ số vùng FHFA · Đơn vị USD</span></footer>
      </main>
    </div>
  </div>
}

createRoot(document.getElementById('root')!).render(<App />)
