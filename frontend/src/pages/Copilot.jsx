import { useState, useRef, useEffect } from 'react'
import { useMutation } from '@tanstack/react-query'
import { fetchCopilot } from '../api/client'

const DEMO_CONTEXT = {
  predicted_mw:  43500,
  overload_prob: 78.0,
  top_shap_features: [
    { feature: 'heat_index',        shap_value: 686.8 },
    { feature: 'lag_1h',            shap_value: 2245.3 },
    { feature: 'cooling_deg_hours', shap_value: 345.4 },
  ],
}

const SUGGESTED_QUESTIONS = [
  'Demand is rising fast and overload risk is 78%. What should I do?',
  'When should I activate load shedding?',
  'What actions should I take during a heatwave?',
  'How do I interpret the SHAP values shown?',
]

function Message({ role, content, sources }) {
  return (
    <div className={`flex gap-3 ${role === 'user' ? 'justify-end' : 'justify-start'}`}>
      {role === 'assistant' && (
        <div className="w-7 h-7 rounded-full bg-accent/20 border border-accent/30 flex items-center justify-center shrink-0 mt-1">
          <span className="text-xs">🤖</span>
        </div>
      )}

      <div className={`max-w-2xl ${role === 'user' ? 'order-first' : ''}`}>
        <div className={`rounded-lg px-4 py-3 text-sm leading-relaxed ${
          role === 'user'
            ? 'bg-accent text-white'
            : 'bg-surface border border-border text-text'
        }`}>
          {/* Render newlines as line breaks */}
         {content.split('\n').map((line, i) => (
  <span key={i}>
    {line.split(/\*\*(.*?)\*\*/g).map((part, j) =>
      j % 2 === 1
        ? <strong key={j} className="text-text font-semibold">{part}</strong>
        : part
    )}
    {i < content.split('\n').length - 1 && <br />}
  </span>
))}
        </div>

        {/* Sources */}
        {sources?.length > 0 && (
          <div className="flex gap-2 mt-2 flex-wrap">
            {sources.map(s => (
              <span key={s}
                className="text-xs bg-surface border border-border text-muted px-2 py-0.5 rounded">
                📄 {s}
              </span>
            ))}
          </div>
        )}
      </div>

      {role === 'user' && (
        <div className="w-7 h-7 rounded-full bg-surface border border-border flex items-center justify-center shrink-0 mt-1">
          <span className="text-xs">👤</span>
        </div>
      )}
    </div>
  )
}

export default function Copilot() {
  const [messages,  setMessages]  = useState([])
  const [input,     setInput]     = useState('')
  const [useContext, setUseContext] = useState(true)
  const bottomRef = useRef(null)

  const mutation = useMutation({
    mutationFn: fetchCopilot,
    onSuccess: (data) => {
      setMessages(prev => [...prev, {
        role:    'assistant',
        content: data.answer,
        sources: data.sources,
      }])
    },
    onError: () => {
      setMessages(prev => [...prev, {
        role:    'assistant',
        content: 'Sorry — the copilot encountered an error. Make sure Ollama is running.',
        sources: [],
      }])
    }
  })

  // Auto-scroll to bottom when messages update
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, mutation.isPending])

  const send = (question) => {
    const q = question || input.trim()
    if (!q) return

    setMessages(prev => [...prev, { role: 'user', content: q }])
    setInput('')

    mutation.mutate({
      question:          q,
      ...(useContext ? DEMO_CONTEXT : {}),
    })
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div className="flex flex-col h-full space-y-4" style={{ height: 'calc(100vh - 120px)' }}>

      {/* Header */}
      <div className="flex items-center justify-between shrink-0">
        <div>
          <h1 className="text-xl font-semibold text-text">AI Copilot</h1>
          <p className="text-sm text-muted mt-1">
            Operational guidance grounded in grid procedures
          </p>
        </div>

        {/* Context toggle */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted">Attach prediction context</span>
          <button
            onClick={() => setUseContext(c => !c)}
            className={`w-10 h-5 rounded-full transition-colors relative ${
              useContext ? 'bg-accent' : 'bg-border'
            }`}
          >
            <div className={`w-4 h-4 bg-white rounded-full absolute top-0.5 transition-transform ${
              useContext ? 'translate-x-5' : 'translate-x-0.5'
            }`} />
          </button>
        </div>
      </div>

      {/* Context bar */}
      {useContext && (
        <div className="bg-surface border border-accent/20 rounded-lg px-4 py-2.5 shrink-0">
          <p className="text-xs text-muted mb-1">Attached context</p>
          <div className="flex gap-6 text-xs">
            <span className="text-text">
              Demand: <span className="text-accent font-mono">
                {DEMO_CONTEXT.predicted_mw.toLocaleString()} MW
              </span>
            </span>
            <span className="text-text">
              Risk: <span className="text-danger font-mono">
                {DEMO_CONTEXT.overload_prob}%
              </span>
            </span>
            <span className="text-text">
              Top driver: <span className="text-warning font-mono">
                {DEMO_CONTEXT.top_shap_features[0].feature}
              </span>
            </span>
          </div>
        </div>
      )}

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-2">

        {/* Empty state */}
        {messages.length === 0 && (
          <div className="space-y-4">
            <div className="text-center py-8">
              <p className="text-2xl mb-2">🤖</p>
              <p className="text-sm text-muted">
                Ask a question about grid operations
              </p>
              <p className="text-xs text-muted mt-1">
                Powered by Llama 3.2 via Ollama — responses take 10-25 seconds
              </p>
            </div>

            {/* Suggested questions */}
            <div className="space-y-2">
              <p className="text-xs text-muted uppercase tracking-wider">
                Suggested questions
              </p>
              {SUGGESTED_QUESTIONS.map(q => (
                <button
                  key={q}
                  onClick={() => send(q)}
                  className="w-full text-left text-sm bg-surface border border-border hover:border-accent text-text px-4 py-2.5 rounded-lg transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Chat messages */}
        {messages.map((m, i) => (
          <Message key={i} {...m} />
        ))}

        {/* Thinking indicator */}
        {mutation.isPending && (
          <div className="flex gap-3 justify-start">
            <div className="w-7 h-7 rounded-full bg-accent/20 border border-accent/30 flex items-center justify-center shrink-0">
              <span className="text-xs">🤖</span>
            </div>
            <div className="bg-surface border border-border rounded-lg px-4 py-3">
              <div className="flex gap-1 items-center">
                <div className="w-1.5 h-1.5 bg-muted rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                <div className="w-1.5 h-1.5 bg-muted rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                <div className="w-1.5 h-1.5 bg-muted rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                <span className="text-xs text-muted ml-2">Thinking...</span>
              </div>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      <div className="shrink-0 flex gap-3">
        <textarea
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Type your question... (Enter to send, Shift+Enter for new line)"
          rows={2}
          disabled={mutation.isPending}
          className="flex-1 bg-surface border border-border focus:border-accent text-text text-sm rounded-lg px-4 py-3 resize-none focus:outline-none placeholder-muted disabled:opacity-50"
        />
        <button
          onClick={() => send()}
          disabled={mutation.isPending || !input.trim()}
          className="bg-accent hover:bg-accent/80 disabled:opacity-50 text-white px-5 rounded-lg transition-colors text-sm font-medium"
        >
          Send
        </button>
      </div>

    </div>
  )
}