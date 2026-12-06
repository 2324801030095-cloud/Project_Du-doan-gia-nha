import { useEffect, useRef, useState, type ReactNode } from 'react'
import { LoaderCircle, Send, Sparkles } from 'lucide-react'
import { describeError, request } from './data'

type Message = { role: 'user' | 'assistant'; content: string; note?: string }
type Reply = { answer: string; mode: 'ai' | 'offline'; model?: string; tools?: string[] }

const suggestions = [
  'Nhà 1.800 sqft ở College Creek, chất lượng 7, xây 2000 giá bao nhiêu?',
  'Mô hình sai số bao nhiêu?',
  'Khu nào đắt nhất?',
  'Giá 5 năm tới tính thế nào?',
]

// Markdown tối giản, an toàn: **đậm**, *nghiêng*, [link](#trang hoặc https://), gạch đầu dòng. Không chèn HTML thô.
function inline(text: string, key: number) {
  const parts: ReactNode[] = []
  const pattern = /\*\*\[([^\]]+)\]\(([^)]+)\)\*\*|\[([^\]]+)\]\(([^)]+)\)|\*\*([^*]+)\*\*|\*([^*]+)\*/g
  let last = 0
  for (const m of text.matchAll(pattern)) {
    parts.push(text.slice(last, m.index))
    const label = m[1] ?? m[3], href = m[2] ?? m[4]
    if (label && href) parts.push(/^(#[a-z-]+|https:\/\/)/.test(href) ? <a key={`${key}-${m.index}`} href={href}>{label}</a> : label)
    else if (m[5]) parts.push(<b key={`${key}-${m.index}`}>{m[5]}</b>)
    else parts.push(<i key={`${key}-${m.index}`}>{m[6]}</i>)
    last = m.index + m[0].length
  }
  parts.push(text.slice(last))
  return parts
}

function Markdown({ text }: { text: string }) {
  return <>{text.split('\n').map((line, i) => {
    const t = line.trim()
    if (!t) return null
    return /^[-*•]\s/.test(t) ? <p key={i} className="bullet">{inline(t.replace(/^[-*•]\s/, ''), i)}</p>
      : <p key={i}>{inline(t.replace(/^#+\s*/, ''), i)}</p>
  })}</>
}

export function Assistant() {
  const [messages, setMessages] = useState<Message[]>([{ role: 'assistant',
    content: 'Chào bạn! Mình **định giá** căn nhà theo mô tả, giải thích **sai số**, **khoảng 80%**, **giá quy đổi FHFA** và **làm sạch dữ liệu** của đề tài. Mọi con số do mô hình của đề tài tính.' }])
  const [question, setQuestion] = useState('')
  const [pending, setPending] = useState(false)
  const end = useRef<HTMLDivElement>(null)
  useEffect(() => { end.current?.scrollIntoView({ block: 'end' }) }, [messages, pending])

  async function send(text: string) {
    const q = text.trim()
    if (!q || pending) return
    const next: Message[] = [...messages, { role: 'user', content: q }]
    setMessages(next); setQuestion(''); setPending(true)
    try {
      const r = await request<Reply>('chat', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: next.slice(1).slice(-20).map(({ role, content }) => ({ role, content })) }),
      })
      const note = r.mode === 'ai' ? `AI · ${r.model}${r.tools?.length ? ' · công cụ: ' + r.tools.join(', ') : ''}` : 'Trợ lý ngoại tuyến'
      setMessages([...next, { role: 'assistant', content: r.answer, note }])
    } catch (error) {
      setMessages([...next, { role: 'assistant', content: describeError(error) }])
    } finally {
      setPending(false)
    }
  }

  return <section className="panel chat-panel">
    <div className="chat-log" aria-live="polite">
      {messages.map((m, i) => <div key={i} className={'bubble ' + m.role}>
        {m.role === 'user' ? <p>{m.content}</p> : <Markdown text={m.content} />}
        {m.note && <small>{m.note}</small>}
      </div>)}
      {pending && <p className="bubble assistant" role="status"><LoaderCircle size={16} className="spin" /> Đang trả lời…</p>}
      <div ref={end} />
    </div>
    {messages.length <= 1 && <div className="selector" aria-label="Câu hỏi gợi ý">
      {suggestions.map((s) => <button key={s} className="chip" onClick={() => void send(s)}>{s}</button>)}
    </div>}
    <form className="chat-input" onSubmit={(e) => { e.preventDefault(); void send(question) }}>
      <Sparkles size={18} aria-hidden="true" />
      <input value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={500}
        placeholder="Hỏi về giá nhà Ames, mô hình, dữ liệu…" aria-label="Câu hỏi cho trợ lý" />
      <button className="primary" disabled={pending || !question.trim()} aria-label="Gửi"><Send size={16} /></button>
    </form>
  </section>
}
